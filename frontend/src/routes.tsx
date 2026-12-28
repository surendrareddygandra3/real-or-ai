import type { RouteObject } from "react-router";
import { Frame } from "./parts/Frame";
import { MembersOnly, VisitorsOnly } from "./parts/Doors";
import { Crash, NotFound } from "./screens/Lost";
import { NotReady } from "./screens/NotReady";
import { LogIn } from "./screens/LogIn";
import { Recover } from "./screens/Recover";
import { SignUp } from "./screens/SignUp";
import { Welcome } from "./screens/Welcome";
import { common } from "./texts/common";

export const routes: RouteObject[] = [
  {
    element: <Frame />,
    errorElement: <Crash />,
    children: [
      { path: "/", element: <Welcome /> },
      { path: "/how-it-works", element: <NotReady title={common.howItWorks} /> },
      {
        element: <VisitorsOnly />,
        children: [
          { path: "/login", element: <LogIn /> },
          { path: "/sign-up", element: <SignUp /> },
          { path: "/forgot-password", element: <Recover /> },
        ],
      },
      {
        element: <MembersOnly />,
        children: [
          { path: "/check", element: <NotReady title={common.check} /> },
          { path: "/history", element: <NotReady title={common.history} /> },
          { path: "/account", element: <NotReady title={common.account} /> },
        ],
      },
      { path: "*", element: <NotFound /> },
    ],
  },
];
