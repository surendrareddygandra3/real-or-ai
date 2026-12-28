import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { readAccount, type Account } from "../api/account";
import { LOGIN_ENDED, ServerError } from "../api/server";
import { startAgain } from "./startAgain";

interface UserState {
  /** undefined while we ask the server, null for a visitor */
  user: Account | null | undefined;
  setUser: (user: Account | null) => void;
  /** true if the login ended while the user was working */
  ended: boolean;
  /** true if the server did not answer, so we don't know who this is */
  offline: boolean;
}

const UserContext = createContext<UserState | null>(null);

export function UserProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Account | null | undefined>(undefined);
  const [ended, setEnded] = useState(false);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let isOpen = true;
    readAccount().then(
      (account) => isOpen && setUser(account),
      (error: unknown) => {
        if (!isOpen) return;
        setOffline(!(error instanceof ServerError) || error.status !== 401);
        setUser(null);
      },
    );
    return () => {
      isOpen = false;
    };
  }, []);

  useEffect(() => {
    const end = () => {
      if (user) setEnded(true);
      setUser(null);
    };
    window.addEventListener(LOGIN_ENDED, end);
    return () => window.removeEventListener(LOGIN_ENDED, end);
  }, [user]);

  // All tabs share one login. So look who is logged in when the user comes back to this tab
  useEffect(() => {
    if (!user) return;
    const look = () => {
      if (document.hidden) return;
      readAccount().then(
        (account) => account.email !== user.email && startAgain(),
        () => {}, // Without a connection nothing changes. If the login has ended, the event above says so
      );
    };
    document.addEventListener("visibilitychange", look);
    window.addEventListener("focus", look);
    return () => {
      document.removeEventListener("visibilitychange", look);
      window.removeEventListener("focus", look);
    };
  }, [user]);

  const state = useMemo(
    () => ({
      user,
      ended,
      offline,
      setUser: (next: Account | null) => {
        setEnded(false);
        setOffline(false);
        setUser(next);
      },
    }),
    [user, ended, offline],
  );
  return <UserContext value={state}>{children}</UserContext>;
}

export function useUser(): UserState {
  const state = useContext(UserContext);
  if (!state) throw new Error("useUser needs a UserProvider");
  return state;
}
