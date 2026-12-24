import { createContext } from "react";
export const Workspace = createContext<{
  name: string;
  leave: () => void;
} | null>(null);
