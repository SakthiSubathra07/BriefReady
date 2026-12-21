import { create } from "zustand";
import type { Project } from "../types/project";
import type { health } from "../services/api";
export const useProject = create<{
  text: string;
  project?: Project;
  server?: Awaited<ReturnType<typeof health>>;
  busy?: string;
  error?: string;
}>(() => ({ text: "" }));
