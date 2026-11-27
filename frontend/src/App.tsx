import { Center, Loader } from "@mantine/core";
import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { Layout } from "./components/Layout";
import { NotFound } from "./pages/NotFound";
import { ChatOne } from "./features/chat-prototypes/ChatOne";
import { ChatTwo } from "./features/chat-prototypes/ChatTwo";
import { ChatThree } from "./features/chat-prototypes/ChatThree";

const Results = lazy(() =>
  import("./pages/Results").then((module) => ({ default: module.Results }))
);
const Analysis = lazy(() =>
  import("./pages/Analysis").then((module) => ({ default: module.Analysis }))
);
const Chat = lazy(() => import("./pages/Chat").then((module) => ({ default: module.Chat })));
const Run = lazy(() => import("./pages/Run").then((module) => ({ default: module.Run })));
const Benchmarks = lazy(() =>
  import("./pages/Benchmarks").then((module) => ({ default: module.Benchmarks }))
);
const RunStatus = lazy(() =>
  import("./pages/RunStatus").then((module) => ({ default: module.RunStatus }))
);

function RouteFallback() {
  return (
    <Center mih="50dvh">
      <Loader aria-label="Loading page" />
    </Center>
  );
}

export function App() {
  return (
    <Layout>
      <ErrorBoundary>
        <Suspense fallback={<RouteFallback />}>
          <Routes>
            <Route path="/" element={<Navigate to="/results" replace />} />
            <Route path="/run" element={<Run />} />
            <Route path="/chains" element={<Navigate to="/run?mode=chain" replace />} />
            <Route path="/benchmarks" element={<Benchmarks />} />
            <Route path="/settings" element={<Navigate to="/benchmarks" replace />} />
            <Route path="/status" element={<RunStatus />} />
            <Route path="/results" element={<Results />} />
            <Route path="/analysis" element={<Analysis />} />
            <Route path="/chat" element={<Chat />} />
            <Route path="/chat1" element={<ChatOne />} />
            <Route path="/chat2" element={<ChatTwo />} />
            <Route path="/chat3" element={<ChatThree />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </ErrorBoundary>
    </Layout>
  );
}
