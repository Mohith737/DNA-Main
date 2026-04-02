import { request as playwrightRequest } from "@playwright/test";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

type AdminKey = {
  kid: string;
  privateKey: string;
};

const THIS_DIR = path.dirname(fileURLToPath(import.meta.url));
const STORAGE_STATE_PATH = path.resolve(THIS_DIR, "..", ".auth", "storage-state.json");
const DEFAULT_API_BASE_URL = "http://localhost:8000";
const DEFAULT_TEST_USER_DOMAIN = "dna.example.com";

function base64UrlEncode(input: Buffer | string): string {
  const buffer = typeof input === "string" ? Buffer.from(input) : input;
  return buffer
    .toString("base64")
    .replace(/=/g, "")
    .replace(/\+/g, "-")
    .replace(/\//g, "_");
}

function normalizePrivateKey(raw: string): string {
  const value = raw.trim().replace(/\\n/g, "\n");
  if (value.includes("BEGIN PRIVATE KEY")) {
    return value;
  }
  try {
    const decoded = Buffer.from(value, "base64").toString("utf8");
    if (decoded.includes("BEGIN PRIVATE KEY")) {
      return decoded;
    }
  } catch {
    // Ignore base64 decode failures; fall back to the raw value.
  }
  return value;
}

function loadAdminKeyFromCli(): AdminKey | null {
  const dnaDir = path.join(os.homedir(), ".dna");
  const activeKeyPath = path.join(dnaDir, "admin_jwt_active.json");
  if (!fs.existsSync(activeKeyPath)) {
    return null;
  }
  const raw = fs.readFileSync(activeKeyPath, "utf8");
  const data = JSON.parse(raw) as { kid?: string; private_key_path?: string };
  if (!data.kid || !data.private_key_path) {
    throw new Error("Invalid ~/.dna/admin_jwt_active.json (missing kid or private_key_path).");
  }
  if (!fs.existsSync(data.private_key_path)) {
    throw new Error(`Admin private key missing at ${data.private_key_path}.`);
  }
  const privateKey = fs.readFileSync(data.private_key_path, "utf8");
  return { kid: data.kid, privateKey };
}

function loadAdminKeyFromEnv(): AdminKey | null {
  const envPrivateKey = process.env.ADMIN_JWT_PRIVATE_KEY;
  if (!envPrivateKey) {
    return null;
  }
  const kid = process.env.ADMIN_JWT_KID;
  if (!kid) {
    throw new Error("ADMIN_JWT_KID is required when using ADMIN_JWT_PRIVATE_KEY.");
  }
  return { kid, privateKey: normalizePrivateKey(envPrivateKey) };
}

function loadAdminKey(): AdminKey {
  const cliKey = loadAdminKeyFromCli();
  if (cliKey) {
    return cliKey;
  }
  const envKey = loadAdminKeyFromEnv();
  if (envKey) {
    return envKey;
  }
  throw new Error(
    "No admin private key found. Create a CLI key pair (dna auth create-key-pair) " +
      "or set ADMIN_JWT_PRIVATE_KEY + ADMIN_JWT_KID.",
  );
}

function makeAdminJwt(privateKey: string, kid: string): string {
  const now = Math.floor(Date.now() / 1000);
  const header = { alg: "RS256", typ: "JWT", kid };
  const payload = { sub: "dna-playwright", iat: now, exp: now + 300 };
  const encodedHeader = base64UrlEncode(JSON.stringify(header));
  const encodedPayload = base64UrlEncode(JSON.stringify(payload));
  const signingInput = `${encodedHeader}.${encodedPayload}`;
  const signature = crypto.createSign("RSA-SHA256").update(signingInput).sign(privateKey);
  return `${signingInput}.${base64UrlEncode(signature)}`;
}

async function callJson(
  baseURL: string,
  token: string,
  pathName: string,
  payload: Record<string, unknown>,
): Promise<void> {
  const api = await playwrightRequest.newContext({ baseURL });
  const response = await api.post(pathName, {
    data: payload,
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok()) {
    const body = await response.text();
    await api.dispose();
    if (response.status() === 404) {
      throw new Error(
        "Playwright setup failed: impersonation is disabled. " +
          "Enable it by setting ALLOW_IMPERSONATE=true and configuring ADMIN_JWT_PUBLIC_KEYS. " +
          "See docs/impersonation.md.",
      );
    }
    throw new Error(`Admin request failed (${response.status()}): ${body}`);
  }
  await api.dispose();
}

async function impersonateAndSaveState(
  baseURL: string,
  token: string,
  email: string,
  fullName: string,
): Promise<void> {
  const api = await playwrightRequest.newContext({ baseURL });
  const response = await api.post("/api/admin/impersonate", {
    data: { email, full_name: fullName },
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok()) {
    const body = await response.text();
    await api.dispose();
    if (response.status() === 404) {
      throw new Error(
        "Playwright setup failed: impersonation is disabled. " +
          "Enable it by setting ALLOW_IMPERSONATE=true and configuring ADMIN_JWT_PUBLIC_KEYS. " +
          "See docs/impersonation.md.",
      );
    }
    throw new Error(`Impersonate failed (${response.status()}): ${body}`);
  }
  fs.mkdirSync(path.dirname(STORAGE_STATE_PATH), { recursive: true });
  await api.storageState({ path: STORAGE_STATE_PATH });
  await api.dispose();
}

export default async function globalSetup(): Promise<void> {
  const apiBaseUrl = process.env.DNA_API_BASE_URL || DEFAULT_API_BASE_URL;
  const testUserDomain = process.env.TEST_USER_DOMAIN || DEFAULT_TEST_USER_DOMAIN;
  const runId = process.env.PLAYWRIGHT_RUN_ID || Date.now().toString();
  const email =
    process.env.DNA_E2E_EMAIL || `e2e-${runId}@${testUserDomain}`;
  const fullName = process.env.DNA_E2E_FULL_NAME || "E2E Test User";

  const { kid, privateKey } = loadAdminKey();
  const token = makeAdminJwt(privateKey, kid);

  await callJson(apiBaseUrl, token, "/api/admin/users", {
    email,
    full_name: fullName,
  });

  await impersonateAndSaveState(apiBaseUrl, token, email, fullName);
}
