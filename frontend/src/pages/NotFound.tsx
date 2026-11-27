import { Button, Container } from "@mantine/core";
import { IconError404 } from "@tabler/icons-react";
import { Link } from "react-router-dom";
import { EmptyState } from "../components/EmptyState";

export function NotFound() {
  return (
    <Container size="sm" py={64}>
      <EmptyState
        icon={IconError404}
        title="Page not found"
        body="The page you were looking for doesn't exist or has been moved."
        color="prism"
        action={
          <Button component={Link} to="/results">
            Back to results
          </Button>
        }
      />
    </Container>
  );
}
