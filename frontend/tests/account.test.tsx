import { screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, test } from "vitest";
import { MEMBER, openWebsite, PERSON } from "./tools";

const CODE = "7KQ2M-XV90B-3TRHD-W5JZ8";
type Replies = Parameters<typeof openWebsite>[1];

// The test browser cannot open and close a <dialog>
beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute("open", "");
    this.querySelector<HTMLElement>("input, button")?.focus();
  };
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute("open");
    this.dispatchEvent(new Event("close"));
  };
});

async function open(replies: Replies = {}) {
  const website = openWebsite("/account", { ...MEMBER, ...replies });
  await screen.findByRole("heading", { level: 1, name: "Account" });
  const part = (name: string) => within(screen.getByRole("region", { name }));
  const sent = (name: string) => website.asked.filter(([asked]) => asked === name).map(([, body]) => body);
  return { ...website, part, sent };
}

test("the name can be changed", async () => {
  const { person, part, sent } = await open({ "PATCH /account": [200, { ...PERSON, name: "New Name" }] });
  expect(screen.getByText(PERSON.email)).toBeTruthy();
  const name = part("Your name");
  const field = name.getByLabelText<HTMLInputElement>("Name");
  expect(field.value).toBe(PERSON.name);

  await person.clear(field);
  await person.click(name.getByRole("button", { name: "Save name" }));
  expect(name.getByText("Enter your name.")).toBeTruthy();
  expect(sent("PATCH /account")).toEqual([]);

  await person.type(field, " New  Name{Enter}");
  expect((await name.findByText("Your new name is saved.")).closest('[role="status"]')).toBeTruthy();
  expect(sent("PATCH /account")).toEqual([{ name: " New  Name" }]);
  expect(field.value).toBe("New Name");
  expect(screen.getByText("New Name").tagName).toBe("STRONG");
});

test("the password can be changed, and the fields are empty afterwards", async () => {
  let isRight = false;
  const { person, part, sent } = await open({
    "PUT /account/password": () => (isRight ? [204] : [403, { detail: "The old password is not correct." }]),
  });
  const password = part("Password");
  const old = password.getByLabelText<HTMLInputElement>("Old password");
  const next = password.getByLabelText<HTMLInputElement>("New password");
  await person.type(next, "short");
  await person.click(password.getByRole("button", { name: "Change password" }));
  expect(password.getByText("Enter your old password.")).toBeTruthy();
  expect(password.getByText("Use at least 8 characters.")).toBeTruthy();
  expect(sent("PUT /account/password")).toEqual([]);

  await person.type(old, "old password");
  await person.type(next, " and long{Enter}");
  await password.findByText("The old password is not correct.");
  expect(next.value).toBe("short and long");

  isRight = true;
  await person.click(password.getByRole("button", { name: "Change password" }));
  await password.findByText("Your password is changed.");
  expect(sent("PUT /account/password").at(-1)).toEqual({ old_password: "old password", new_password: "short and long" });
  expect([old.value, next.value]).toEqual(["", ""]);
  expect(password.queryByText("The old password is not correct.")).toBeNull();
});

test("a new recovery code is shown until the user saved it", async () => {
  const { person, part, sent } = await open({ "POST /account/recovery-code": [200, { ...PERSON, recovery_code: CODE }] });
  const code = part("Recovery code");
  await person.click(code.getByRole("button", { name: "Get a new code" }));
  expect(code.getByText("Enter your password.")).toBeTruthy();
  await person.type(code.getByLabelText("Your password"), "my password{Enter}");
  await code.findByText(CODE);
  expect(document.activeElement).toBe(code.getByRole("heading"));
  expect(sent("POST /account/recovery-code")).toEqual([{ password: "my password" }]);
  await person.click(code.getByLabelText("I saved the code"));
  await person.click(code.getByRole("button", { name: "Go on" }));
  await code.findByText("Your new recovery code is ready to use.");
  expect(screen.queryByText(CODE)).toBeNull();
  expect(code.getByLabelText<HTMLInputElement>("Your password").value).toBe("");
});

test("clearing the history needs a yes", async () => {
  const { person, part, sent } = await open({ "DELETE /checks": [204] });
  const clear = part("Clear history");
  await person.click(clear.getByRole("button", { name: "Clear history" }));
  const dialog = within(clear.getByRole("dialog", { name: "Clear your whole history?" }));
  expect(dialog.getByText(/cannot be undone/)).toBeTruthy();
  expect(document.activeElement).toBe(dialog.getByRole("button", { name: "Cancel" }));
  await person.click(dialog.getByRole("button", { name: "Cancel" }));
  expect(clear.queryByRole("dialog")).toBeNull();
  expect(sent("DELETE /checks")).toHaveLength(0);

  await person.click(clear.getByRole("button", { name: "Clear history" }));
  await person.click(clear.getByRole("button", { name: "Delete all checks" }));
  await clear.findByText("Your history is empty now.");
  expect(sent("DELETE /checks")).toHaveLength(1);
  expect(clear.queryByRole("dialog")).toBeNull();
});

test("if clearing fails, the question stays open with the message", async () => {
  const text = "The photo could not be deleted.";
  const { person, part } = await open({ "DELETE /checks": [500, { detail: text }] });
  const clear = part("Clear history");
  await person.click(clear.getByRole("button", { name: "Clear history" }));
  await person.click(clear.getByRole("button", { name: "Delete all checks" }));
  expect(await within(clear.getByRole("dialog")).findByText(text)).toBeTruthy();
});

test("logging out goes to the start, without a message about an ended login", async () => {
  const { person, part, router } = await open({ "POST /logout": [204] });
  const visited: string[] = [];
  router.subscribe(({ location }) => visited.push(location.pathname));
  await person.click(part("Log out").getByRole("button", { name: "Log out" }));
  await screen.findByRole("link", { name: "Log in" });
  expect(router.state.location.pathname).toBe("/");
  expect(visited).not.toContain("/login");
  await person.click(screen.getByRole("link", { name: "Log in" }));
  await screen.findByRole("heading", { name: "Welcome back" });
  expect(screen.queryByText(/Your login has ended/)).toBeNull();
});

test("if logging out fails, the user stays and gets the message", async () => {
  const { person, part, router } = await open({ "POST /logout": [0] });
  await person.click(part("Log out").getByRole("button", { name: "Log out" }));
  await part("Log out").findByText(/no connection/);
  expect(router.state.location.pathname).toBe("/account");
});

test("deleting the account needs the password", async () => {
  let isRight = false;
  const { person, part, sent, router } = await open({
    "POST /account/delete": () => (isRight ? [204] : [403, { detail: "The password is not correct." }]),
  });
  const visited: string[] = [];
  router.subscribe(({ location }) => visited.push(location.pathname));
  await person.click(part("Delete account").getByRole("button", { name: "Delete account" }));
  const dialog = within(screen.getByRole("dialog", { name: "Delete your account?" }));
  expect(dialog.getByText(/all your checks and photos will be deleted for ever/)).toBeTruthy();
  const yes = dialog.getByRole("button", { name: "Delete for ever" });
  await person.click(yes);
  expect(dialog.getByText("Enter your password.")).toBeTruthy();
  expect(sent("POST /account/delete")).toEqual([]);

  await person.type(dialog.getByLabelText("Your password"), "my password");
  await person.click(yes);
  await dialog.findByText("The password is not correct.");
  isRight = true;
  await person.click(yes);
  await waitFor(() => expect(router.state.location.pathname).toBe("/"));
  await screen.findByRole("link", { name: "Log in" });
  expect(sent("POST /account/delete").at(-1)).toEqual({ password: "my password" });
  expect(visited).not.toContain("/login");
});
