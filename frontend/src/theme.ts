import { createTheme, MantineColorsTuple } from "@mantine/core";

const prismViolet: MantineColorsTuple = [
  "#f3efff",
  "#e3d9fb",
  "#c4b0f2",
  "#a382eb",
  "#875ce5",
  "#7645e1",
  "#6d38df",
  "#5b2bc6",
  "#5126b1",
  "#451e9b",
];

const prismDark: MantineColorsTuple = [
  "#c9cbd0",
  "#b0b2b8",
  "#96989f",
  "#5f626a",
  "#383c45",
  "#292d35",
  "#1c2027",
  "#0b0e12",
  "#080b0f",
  "#05070a",
];

export function createPrismTheme() {
  return createTheme({
    primaryColor: "prism",
    primaryShade: { light: 7, dark: 7 },
    autoContrast: true,
    luminanceThreshold: 0.35,
    colors: {
      prism: prismViolet,
      dark: prismDark,
    },
    fontFamily:
      "'Source Sans 3', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    fontFamilyMonospace:
      "'Fragment Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
    headings: {
      fontFamily:
        "'Afacad Flux', 'Source Sans 3', sans-serif",
      fontWeight: "600",
    },
    defaultRadius: "lg",
    defaultGradient: {
      from: "prism.5",
      to: "violet.6",
      deg: 135,
    },
    focusRing: "auto",
    shadows: {
      xs: "0 1px 2px rgba(8, 15, 29, 0.08)",
      sm: "0 2px 8px rgba(8, 15, 29, 0.10)",
      md: "0 8px 24px rgba(8, 15, 29, 0.14)",
      lg: "0 16px 40px rgba(8, 15, 29, 0.18)",
      xl: "0 24px 56px rgba(8, 15, 29, 0.22)",
    },
    components: {
      Card: {
        defaultProps: {
          withBorder: true,
          shadow: "xs",
          padding: "lg",
          radius: "lg",
        },
      },
      Button: {
        defaultProps: {
          radius: "xl",
        },
      },
      ActionIcon: {
        defaultProps: {
          radius: "xl",
        },
      },
      Select: {
        defaultProps: {
          radius: "xl",
        },
      },
      MultiSelect: {
        defaultProps: {
          radius: "xl",
        },
      },
      NumberInput: {
        defaultProps: {
          radius: "xl",
        },
      },
      TextInput: {
        defaultProps: {
          radius: "xl",
        },
      },
      Textarea: {
        defaultProps: {
          radius: "lg",
        },
      },
      Tabs: {
        defaultProps: {
          keepMounted: false,
        },
      },
    },
  });
}

export const theme = createPrismTheme();
