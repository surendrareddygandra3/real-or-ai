import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import * as browser from "../src/parts/startAgain";
import { answer, input, makeCheck, photo, upload, useUploads } from "./uploads";
import { MEMBER, openWebsite, PERSON } from "./tools";

beforeEach(useUploads);

const dropOnPage = () => {
  const event = new Event("drop", { bubbles: true, cancelable: true });
  Object.assign(event, { dataTransfer: { types: ["Files"], files: [] } });
  window.dispatchEvent(event);
  return event.defaultPrevented;
};
const leavePage = () => {
  const event = new Event("beforeunload", { cancelable: true });
  window.dispatchEvent(event);
  return event.defaultPrevented;
};

/** Come back to this tab. The website may start to listen a little later than it shows its first text. */
const comeBack = () => act(async () => void document.dispatchEvent(new Event("visibilitychange")));

test("a photo that is dropped on another screen does not replace the website", async () => {
  openWebsite("/how-it-works", MEMBER);
  await screen.findByRole("heading", { level: 1 });
  expect(dropOnPage()).toBe(true);
});

test("the browser asks before the page is closed during a check, and only then", async () => {
  const { person } = openWebsite("/check", MEMBER);
  await person.upload(await input(), photo());
  await upload(0);
  expect(leavePage()).toBe(true);
  await answer(0, 200, makeCheck("tree"));
  await screen.findByRole("heading", { level: 1, name: "Real photo" });
  expect(leavePage()).toBe(false);
});

test("a result that got ready while the user looked at another screen is shown", async () => {
  const { person, router } = openWebsite("/check", MEMBER);
  await person.upload(await input(), photo());
  await upload(0);
  await person.click(screen.getByRole("link", { name: "How it works" }));
  await answer(0, 200, makeCheck("tree"));
  await person.click(screen.getByRole("link", { name: "Check" }));
  expect(await screen.findByRole("heading", { level: 1, name: "Real photo" })).toBeTruthy();
  await act(async () => router.navigate("/check")); // seen now, so this is a new start
  expect(await screen.findByRole("heading", { name: "Is it real?" })).toBeTruthy();
});

test("deleting one photo of several does not stop the others", async () => {
  const { person } = openWebsite("/check", { ...MEMBER, "DELETE /checks/a": [204] });
  await person.upload(await input(), [photo("a.jpg"), photo("b.jpg"), photo("c.jpg")]);
  await answer(0, 200, makeCheck("a"));
  const second = await upload(1);
  await person.click(await screen.findByRole("link", { name: /a\.jpg/ }));
  expect(screen.queryByRole("button", { name: "Check another photo" })).toBeNull(); // it would stop the others
  await person.click(await screen.findByRole("button", { name: "Delete this check" }));
  await person.click(screen.getByRole("button", { name: "Delete", hidden: true }));
  await screen.findByText("Checking 2 files");
  expect(second.isStopped).toBe(false);
  await answer(1, 200, makeCheck("b"));
  await answer(2, 200, makeCheck("c"));
  expect(await screen.findByText("2 real, 0 AI-generated, 0 not sure")).toBeTruthy();
});

test("a photo that was deleted in the history is not a broken picture on the sheet", async () => {
  const { person } = openWebsite("/check", MEMBER);
  await person.upload(await input(), [photo("a.jpg"), photo("b.jpg")]);
  await answer(0, 200, makeCheck("a"));
  await answer(1, 200, makeCheck("b"));
  const link = await screen.findByRole("link", { name: /a\.jpg/ });
  fireEvent.error(link.querySelector("img")!);
  expect(await screen.findByText("This photo was deleted.")).toBeTruthy();
  expect(screen.queryByRole("link", { name: /a\.jpg/ })).toBeNull();
});

test("another account in another tab starts the website again", async () => {
  const again = vi.spyOn(browser, "startAgain").mockImplementation(() => {});
  let email = PERSON.email;
  openWebsite("/account", { "GET /account": () => [200, { ...PERSON, email }] });
  await screen.findByText(PERSON.email);
  await comeBack();
  expect(again).not.toHaveBeenCalled();
  email = "other@example.com";
  await waitFor(async () => {
    await comeBack();
    expect(again).toHaveBeenCalled();
  });
});

test("logging out in another tab logs out here too", async () => {
  let isIn = true;
  openWebsite("/account", { "GET /account": () => (isIn ? [200, PERSON] : [401, { detail: "Log in first." }]) });
  await screen.findByText(PERSON.email);
  isIn = false;
  await waitFor(async () => {
    await comeBack();
    expect(screen.queryByText(PERSON.email)).toBeNull();
  });
});

test("the camera says it when the connection to the camera is lost", async () => {
  const track = Object.assign(new EventTarget(), { stop: vi.fn(), getSettings: () => ({}) });
  const stream = { getTracks: () => [track], getVideoTracks: () => [track] };
  const devices = { getUserMedia: async () => stream, enumerateDevices: async () => [] };
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: devices });
  const { person } = openWebsite("/check", MEMBER);
  await person.click(await screen.findByRole("button", { name: "Take a photo" }));
  await act(async () => void track.dispatchEvent(new Event("ended")));
  expect(screen.getByText(/The camera has stopped/)).toBeTruthy();
});

test("the title does not say that all is done if no photo could be checked", async () => {
  const { person } = openWebsite("/check", MEMBER);
  await person.upload(await input(), [photo("a.jpg"), photo("b.jpg")]);
  await answer(0, 0, null);
  await answer(1, 0, null);
  expect(await screen.findByRole("heading", { level: 1, name: "Nothing was checked" })).toBeTruthy();
});
