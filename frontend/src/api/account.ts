import { ask } from "./server";

export interface Account {
  name: string;
  email: string;
}

export interface AccountWithCode extends Account {
  recovery_code: string;
}

export const readAccount = () => ask<Account>("GET", "/account");
export const createAccount = (name: string, email: string, password: string) =>
  ask<AccountWithCode>("POST", "/accounts", { name, email, password });
export const logIn = (email: string, password: string) => ask<Account>("POST", "/login", { email, password });
export const logOut = () => ask<null>("POST", "/logout");
export const recover = (email: string, recovery_code: string, new_password: string) =>
  ask<AccountWithCode>("POST", "/recover", { email, recovery_code, new_password });
export const changeName = (name: string) => ask<Account>("PATCH", "/account", { name });
export const changePassword = (old_password: string, new_password: string) =>
  ask<null>("PUT", "/account/password", { old_password, new_password });
export const newRecoveryCode = (password: string) =>
  ask<AccountWithCode>("POST", "/account/recovery-code", { password });
export const deleteAccount = (password: string) => ask<null>("POST", "/account/delete", { password });
