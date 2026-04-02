import FormControl from "@mui/material/FormControl";
import InputLabel from "@mui/material/InputLabel";
import Select, { type SelectProps } from "@mui/material/Select";

type DnaSelectProps = SelectProps & {
  /** The visible label rendered above the select. */
  inputLabel?: string;
  /** Minimum width. Defaults to 160. */
  minWidth?: number;
};

/**
 * DnaSelect – dropdown selector.
 *
 * Wraps MUI Select inside a FormControl with an optional InputLabel.
 * Pass `<MenuItem>` children for options.
 */
export function DnaSelect({
  inputLabel,
  minWidth = 160,
  children,
  ...rest
}: DnaSelectProps) {
  const labelId = inputLabel
    ? `dna-select-${inputLabel.toLowerCase().replace(/\s+/g, "-")}`
    : undefined;

  return (
    <FormControl size="small" sx={{ minWidth }}>
      {inputLabel && <InputLabel id={labelId}>{inputLabel}</InputLabel>}
      <Select labelId={labelId} label={inputLabel} {...rest}>
        {children}
      </Select>
    </FormControl>
  );
}
