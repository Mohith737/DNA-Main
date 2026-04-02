import Checkbox, { type CheckboxProps } from "@mui/material/Checkbox";
import FormControlLabel from "@mui/material/FormControlLabel";

type DnaCheckboxProps = CheckboxProps & {
  /** Label displayed next to the checkbox. */
  label: string;
};

/**
 * DnaCheckbox – labelled checkbox input.
 *
 * Renders a MUI Checkbox wrapped in a FormControlLabel.
 */
export function DnaCheckbox({ label, ...rest }: DnaCheckboxProps) {
  return (
    <FormControlLabel
      control={<Checkbox size="small" {...rest} />}
      label={label}
      slotProps={{ typography: { variant: "body2" } }}
    />
  );
}
