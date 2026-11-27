import { Alert, Button, Center, Code, Stack, Text } from "@mantine/core";
import { IconAlertTriangle } from "@tabler/icons-react";
import { Component, type ErrorInfo, type ReactNode } from "react";

interface ErrorBoundaryState {
  error: Error | null;
}

export class ErrorBoundary extends Component<
  { children: ReactNode },
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Unhandled UI error", error, info.componentStack);
  }

  private reset = () => {
    this.setState({ error: null });
  };

  render() {
    const { error } = this.state;
    if (!error) return this.props.children;

    return (
      <Center mih="60dvh" p="lg">
        <Alert
          color="red"
          icon={<IconAlertTriangle size={20} />}
          title="Something went wrong"
          maw={640}
        >
          <Stack gap="sm">
            <Text size="sm">
              The page hit an unexpected error. You can retry, or reload the app if it keeps
              happening.
            </Text>
            <Code block style={{ maxHeight: 160, overflow: "auto" }}>
              {error.message}
            </Code>
            <Button.Group>
              <Button variant="default" onClick={this.reset}>
                Try again
              </Button>
              <Button onClick={() => window.location.reload()}>Reload app</Button>
            </Button.Group>
          </Stack>
        </Alert>
      </Center>
    );
  }
}
