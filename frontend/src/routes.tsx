import type { RouteObject } from "react-router";
import { Frame } from "./parts/Frame";
import { MembersOnly, VisitorsOnly } from "./parts/Doors";
import { Crash, NotFound } from "./screens/Lost";
import { Account } from "./screens/Account";
import { Check } from "./screens/Check";
import { Example } from "./screens/Example";
import { History } from "./screens/History";
import { HowItWorks } from "./screens/HowItWorks";
import { LogIn } from "./screens/LogIn";
import { Privacy } from "./screens/Privacy";
import { Questions } from "./screens/Questions";
import { Recover } from "./screens/Recover";
import { Result } from "./screens/Result";
import { SignUp } from "./screens/SignUp";
import { Welcome } from "./screens/Welcome";

export const routes: RouteObject[] = [
  {
    element: <Frame />,
    errorElement: <Crash />,
    children: [
      { path: "/", element: <Welcome /> },
      { path: "/example/:name", element: <Example /> },
      { path: "/how-it-works", element: <HowItWorks /> },
      { path: "/questions", element: <Questions /> },
      { path: "/privacy", element: <Privacy /> },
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
          { path: "/check", element: <Check /> },
          { path: "/check/:id", element: <Result /> },
          { path: "/history", element: <History /> },
          { path: "/account", element: <Account /> },
        ],
      },
      { path: "*", element: <NotFound /> },
    ],
  },
];
