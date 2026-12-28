import { Navigate, Outlet, useLocation } from "react-router";
import { common } from "../texts/common";
import { useUser } from "./UserContext";

const Waiting = () => (
  <main id="content" className="waiting" aria-busy="true">
    <span className="hidden-text">{common.loading}</span>
  </main>
);

/** Screens for users who are logged in. Others go to the login, and come back afterwards. */
export function MembersOnly() {
  const { user } = useUser();
  const { pathname, search } = useLocation();
  if (user === undefined) return <Waiting />;
  return user ? <Outlet /> : <Navigate to="/login" replace state={{ from: pathname + search }} />;
}

/** The login screens. Users who are logged in don't need them. */
export function VisitorsOnly() {
  const { user } = useUser();
  const from = (useLocation().state as { from?: string } | null)?.from;
  if (user === undefined) return <Waiting />;
  return user ? <Navigate to={from ?? "/check"} replace /> : <Outlet />;
}
