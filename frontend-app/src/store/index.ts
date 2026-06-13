import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { User, Kb } from '../api';

interface AuthState {
  token: string | null;
  user: User | null;
  isAuthenticated: boolean;
  login: (token: string, user: User) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      isAuthenticated: false,
      login: (token, user) => set({ token, user, isAuthenticated: true }),
      logout: () => set({ token: null, user: null, isAuthenticated: false }),
    }),
    { name: 'auth' }
  )
);

interface KbState {
  kbs: Kb[];
  selectedKbId: number | null;
  setKbs: (kbs: Kb[]) => void;
  setSelectedKbId: (id: number | null) => void;
  addKb: (kb: Kb) => void;
  removeKb: (id: number) => void;
}

export const useKbStore = create<KbState>((set) => ({
  kbs: [],
  selectedKbId: null,
  setKbs: (kbs) => set({ kbs }),
  setSelectedKbId: (id) => set({ selectedKbId: id }),
  addKb: (kb) => set((s) => ({ kbs: [kb, ...s.kbs] })),
  removeKb: (id) => set((s) => ({ kbs: s.kbs.filter((k) => k.id !== id) })),
}));
