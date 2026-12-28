import { screen, waitFor } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { MEMBER, openWebsite, PERSON, VISITOR } from "./tools";

const CODE = "7KQ2M-XV90B-3TRHD-W5JZ8";
const title = (name: string | RegExp) => screen.findByRole("heading", { level: 1, name });

test("a visitor who opens a private screen logs in and comes back to it", async () => {
  const { router, person, asked } = openWebsite("/history?answer=ai", { ...VISITOR, "POST /login": [200, PERSON] });
  await title("Welcome back");
  await person.type(screen.getByLabelText("Email"), PERSON.email);
  await person.type(screen.getByLabelText("Password"), "a good password");
  await person.click(screen.getByRole("button", { name: "Log in" }));
  await title("History");
  expect(router.state.location.search).toBe("?answer=ai");
  expect(asked).toContainEqual(["POST /login", { email: PERSON.email, password: "a good password" }]);
});

test("empty fields get a message, and nothing is sent", async () => {
  const { person, asked } = openWebsite("/login", VISITOR);
  await title("Welcome back");
  await person.click(screen.getByRole("button", { name: "Log in" }));
  expect(screen.getByLabelText("Email")).toHaveProperty("ariaInvalid", "true");
  expect(screen.getByText("Enter your password.")).toBeTruthy();
  await waitFor(() => expect(document.activeElement).toBe(screen.getByLabelText("Email")));
  expect(asked.some(([name]) => name === "POST /login")).toBe(false);
});

test("the message of the server is shown, and the email stays", async () => {
  const text = "The email or password is not correct.";
  const { person } = openWebsite("/login", { ...VISITOR, "POST /login": [401, { detail: text }] });
  await title("Welcome back");
  await person.type(screen.getByLabelText("Email"), PERSON.email);
  await person.type(screen.getByLabelText("Password"), "wrong{Enter}");
  expect((await screen.findByRole("alert")).textContent).toBe(text);
  expect(screen.getByLabelText<HTMLInputElement>("Email").value).toBe(PERSON.email);
});

test("the password can be shown and hidden", async () => {
  const { person } = openWebsite("/login", VISITOR);
  await title("Welcome back");
  const field = screen.getByLabelText<HTMLInputElement>("Password");
  const button = screen.getByRole("button", { name: "Show the password" });
  await person.click(button);
  expect(field.type).toBe("text");
  await person.click(button);
  expect(field.type).toBe("password");
});

test("a new user must save the recovery code before going on", async () => {
  const { person, asked } = openWebsite("/sign-up", {
    ...VISITOR,
    "POST /accounts": [201, { ...PERSON, recovery_code: CODE }],
  });
  await title("Create your account");
  await person.type(screen.getByLabelText("Name"), PERSON.name);
  await person.type(screen.getByLabelText("Email"), PERSON.email);
  await person.type(screen.getByLabelText("Password"), "short");
  await person.click(screen.getByRole("button", { name: "Create account" }));
  expect(screen.getByText("Use at least 8 characters.")).toBeTruthy();
  expect(asked.some(([name]) => name === "POST /accounts")).toBe(false);

  await person.type(screen.getByLabelText("Password"), " but now longer");
  await person.click(screen.getByRole("button", { name: "Create account" }));
  await title("Save your recovery code");
  expect(screen.getByText(CODE)).toBeTruthy();
  const goOn = screen.getByRole<HTMLButtonElement>("button", { name: "Go on" });
  expect(goOn.disabled).toBe(true);
  await person.click(screen.getByLabelText("I saved the code"));
  await person.click(goOn);
  await title("Is it real?");
  expect(screen.queryByText(CODE)).toBeNull();
});

test("the recovery code can be copied", async () => {
  const { person } = openWebsite("/sign-up", {
    ...VISITOR,
    "POST /accounts": [201, { ...PERSON, recovery_code: CODE }],
  });
  await title("Create your account");
  await person.type(screen.getByLabelText("Name"), PERSON.name);
  await person.type(screen.getByLabelText("Email"), PERSON.email);
  await person.type(screen.getByLabelText("Password"), "a good password{Enter}");
  await person.click(await screen.findByRole("button", { name: "Copy" }));
  expect(await navigator.clipboard.readText()).toBe(CODE);
  await screen.findByRole("button", { name: "Copied" });
  vi.spyOn(navigator.clipboard, "writeText").mockRejectedValue(new Error("not allowed"));
  await person.click(screen.getByRole("button", { name: "Copied" }));
  await screen.findByText(/Copying did not work/);
});

test("a user who forgot the password gets a new one with the code", async () => {
  const { person, asked } = openWebsite("/forgot-password", {
    ...VISITOR,
    "POST /recover": [200, { ...PERSON, recovery_code: "NEW00-XV90B-3TRHD-W5JZ8" }],
  });
  await title("Get back into your account");
  await person.type(screen.getByLabelText("Email"), PERSON.email);
  await person.type(screen.getByLabelText("Recovery code"), CODE);
  await person.type(screen.getByLabelText("New password"), "another password{Enter}");
  await screen.findByText("NEW00-XV90B-3TRHD-W5JZ8");
  expect(asked.at(-1)).toEqual([
    "POST /recover",
    { email: PERSON.email, recovery_code: CODE, new_password: "another password" },
  ]);
});

test("a user who is logged in does not see the login again", async () => {
  openWebsite("/login", MEMBER);
  await title("Is it real?");
});

test("without a connection the visitor gets a clear message", async () => {
  const { person } = openWebsite("/login", { "GET /account": [0], "POST /login": [502] });
  await title("Welcome back");
  expect(screen.getByRole("alert").textContent).toMatch(/no connection/);
  await person.type(screen.getByLabelText("Email"), PERSON.email);
  await person.type(screen.getByLabelText("Password"), "a good password{Enter}");
  await waitFor(() => expect(screen.getByRole("alert").textContent).toMatch(/no connection/));
});

test("a second click does not send the form twice", async () => {
  const { person, asked } = openWebsite("/login", { ...VISITOR, "POST /login": [200, PERSON] });
  await title("Welcome back");
  await person.type(screen.getByLabelText("Email"), PERSON.email);
  await person.type(screen.getByLabelText("Password"), "a good password");
  await person.dblClick(screen.getByRole("button", { name: "Log in" }));
  await title("Is it real?");
  expect(asked.filter(([name]) => name === "POST /login")).toHaveLength(1);
});
