import { useEffect } from "react";
import { Link, NavLink, Outlet, ScrollRestoration, useLocation } from "react-router";
import { CheckingProvider } from "../screens/check/CheckingContext";
import { APP_NAME, common } from "../texts/common";
import { Icon } from "./Icon";
import { useTheme } from "./useTheme";
import { useUser } from "./UserContext";
import "./Frame.css";

const LINKS = [
  { to: "/check", icon: "check", text: common.check },
  { to: "/history", icon: "history", text: common.history },
  { to: "/how-it-works", icon: "howItWorks", text: common.howItWorks },
  { to: "/account", icon: "account", text: common.account },
] as const;

/** Outside of the check screen, a dropped photo would replace the whole website in this tab. */
function useNoDrop() {
  useEffect(() => {
    const refuse = (event: DragEvent) => {
      if (event.defaultPrevented || !event.dataTransfer?.types.includes("Files")) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = "none";
    };
    window.addEventListener("dragover", refuse);
    window.addEventListener("drop", refuse);
    return () => {
      window.removeEventListener("dragover", refuse);
      window.removeEventListener("drop", refuse);
    };
  }, []);
}

/** What is around every screen: the top with the menu. On phones the menu is at the bottom. */
export function Frame() {
  return (
    <CheckingProvider>
      <FrameParts />
    </CheckingProvider>
  );
}

function FrameParts() {
  const { user } = useUser();
  const [theme, changeTheme] = useTheme();
  useNoDrop();
  const isWelcome = useLocation().pathname === "/";
  return (
    <div className={`frame ${isWelcome ? "is-welcome" : ""} ${user ? "is-member" : ""}`}>
      <a className="skip" href="#content">
        {common.skip}
      </a>
      <header className="top">
        <Link to="/" className="brand" viewTransition>
          <svg viewBox="0 0 32 32" aria-hidden="true">
            <path d="M12 5C22 2 29 8 28 17 27 27 17 30 9 27 2 23 3 8 20 6" />
          </svg>
          {APP_NAME}
        </Link>
        <nav aria-label={common.mainMenu}>
          {user ? (
            <div className="tabs">
              {LINKS.map(({ to, icon, text }) => (
                <NavLink key={to} to={to} viewTransition>
                  <Icon name={icon} />
                  {text}
                </NavLink>
              ))}
            </div>
          ) : (
            // Nothing until we know who this is. Otherwise members would see this menu for a moment
            user === null && (
              <>
                <NavLink to="/how-it-works" viewTransition>
                  {common.howItWorks}
                </NavLink>
                <NavLink to="/login" viewTransition>
                  {common.logIn}
                </NavLink>
              </>
            )
          )}
          <button className="theme" onClick={changeTheme} aria-label={theme === "dark" ? common.toLight : common.toDark}>
            <Icon name={theme === "dark" ? "sun" : "moon"} />
          </button>
        </nav>
      </header>
      <Outlet />
      <footer className="end">
        <p>{common.canBeWrong}</p>
        <nav aria-label={common.moreMenu}>
          <Link to="/questions" viewTransition>
            {common.questions}
          </Link>
          <Link to="/privacy" viewTransition>
            {common.privacy}
          </Link>
        </nav>
      </footer>
      {/* A page that was opened by its address has the key "default". It must not get the place of another page */}
      <ScrollRestoration getKey={({ key, pathname }) => (key === "default" ? pathname : key)} />
    </div>
  );
}
