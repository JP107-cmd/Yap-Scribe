interface WorkerStateEvent {
  type: "state";
  state: string;
  status: string;
}

interface WorkerResultEvent {
  type: "result";
  text: string;
  metrics?: Record<string, number>;
  auto_typed?: boolean;
}

interface WorkerErrorEvent {
  type: "error";
  message: string;
}

interface WorkerPreferencesEvent {
  type: "preferences";
  model: string;
  keep_alive: string;
  auto_type: boolean;
}

type WorkerEvent = WorkerStateEvent | WorkerResultEvent | WorkerErrorEvent | WorkerPreferencesEvent;

interface YapScribeApi {
  sendWorkerCommand: (message: Record<string, unknown>) => void;
  onWorkerEvent: (callback: (message: WorkerEvent) => void) => () => void;
  hideOverlay: () => void;
  quit: () => void;
  resetPosition: () => void;
  savePosition: (x: number, y: number) => void;
}

declare global {
  interface Window {
    yapScribe: YapScribeApi;
  }
}

export {};
