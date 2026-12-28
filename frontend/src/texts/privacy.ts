export const privacy = {
  title: "Privacy",
  lead: "Your photos are yours. Here is exactly what this app saves, what it does not save, and how you delete it.",

  savedTitle: "What we save",
  saved: [
    { what: "Your name and email", why: "For your account. We also save the day when you created it. We do not send you emails." },
    {
      what: "Your password and recovery code, scrambled",
      why: "Nobody can read them, also not us. The password is scrambled with Argon2id, a method that makes guessing very slow. The recovery code is long and random, and it is scrambled too (SHA-256).",
    },
    {
      what: "A small copy of each photo you check",
      why: "At most 1280 pixels wide or high, so that you can see it in your history.",
    },
    {
      what: "The middle square of the photo",
      why: "This is the part that the models get. We need it to show you which parts were important.",
    },
    {
      what: "The result of each check",
      why: "The file name, the size of the photo in pixels, the date and time, the answers of both models, and the important parts. If you tell us that an answer was right or wrong, we save that too.",
    },
  ],

  notSavedTitle: "What we do not save",
  notSaved: [
    "The original file of your photo",
    "Hidden details in the file, such as the place where you took the photo",
    "Files that the app could not use",
    "Your real password or recovery code",
  ],

  neverTitle: "What we never do",
  never: [
    { what: "No other company gets your photos.", why: "Both models run on our own server. We do not use the AI service of another company." },
    { what: "Your photos are not used for training.", why: "The models do not learn from what you check." },
    { what: "No ads and no tracking.", why: "We do not watch what you do on other websites, and we do not sell or share your data." },
  ],

  whoTitle: "Who can see your photos",
  who: "In the app, only you, after you log in. For other users your checks do not exist. The photos are normal files on our server, so the people who run the server could open them. Do not upload a photo that nobody else may ever see.",

  cookieTitle: "One cookie, for your login",
  cookie: "When you log in, your browser keeps one cookie for up to 30 days. It is needed so that you stay logged in. It is deleted when you log out, and other websites cannot use it.",
  theme: "If you choose light or dark colours, your browser remembers that too. This choice is not sent to us.",

  serverTitle: "What the server writes down",
  server: "The server keeps a list of technical events to find errors, for example the file size and the answers of a check. This list has no names, emails, file names, photos or passwords. To stop people from guessing passwords, the server also counts login tries for each email and internet address. It keeps this only in its memory for a short time.",

  deleteTitle: "How to delete your data",
  deleteText: "Deleting is for ever. We cannot bring anything back.",
  deleting: [
    { what: "One check", why: "Open it in your history and delete it. Its photo is deleted too." },
    { what: "Your whole history", why: "Delete all checks and photos together, on the page “Account”. Your account stays." },
    { what: "Your account", why: "Also on the page “Account”. This deletes your name, email, logins, checks and photos. You need your password for it." },
  ],
  toHistory: "Go to your history",
  toAccount: "Go to your account",

  project: "This is a student project, not a company. Use it to learn and to try it out.",
};
