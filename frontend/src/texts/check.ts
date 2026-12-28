import { common } from "./common";

/** The largest photo. The server has the same number in photo_check.py */
export const MOST_MEGABYTES = 25;

export const check = {
  title: "Is it real?",
  drop: "Drop photos here",
  add: "Add your photos",
  dropNow: "Let go to check",
  choose: "Choose photos",
  camera: "Take a photo",
  limits: `Up to 10 photos, ${MOST_MEGABYTES} MB each`,
  aside: "No photo at hand?",
  asideText: "Look at one of these results.",
  files: "JPG, PNG, WebP and HEIC work. You can also paste a photo. Original photos give better answers than screenshots.",
  tooMany: (all: number, most: number) => `You chose ${all} files. Only the first ${most} are checked.`,
  tooBig: `This photo is larger than ${MOST_MEGABYTES} MB. Choose a smaller one.`,
  notPhoto: "This file is not a photo we can read. Choose a JPG, PNG, WebP or HEIC file.",
  empty: "This file is empty. Choose another one.",
  again: "Try again",
  busyTitle: "Checking",
  sending: (percent: number) => (percent < 100 ? `Sending your photo, ${percent}%` : "Two models are looking at it."),
  cancel: "Cancel",
  stop: "Stop",
  manyTitle: (count: number) => `Checking ${count} files`,
  manyText: "You can open a photo as soon as it is ready.",
  doneTitle: "All done",
  noneTitle: "Nothing was checked",
  waiting: "Waiting",
  working: "Checking…",
  notChecked: "Not checked",
  stopped: "You stopped before this one.",
  deleted: "This photo was deleted.",
  more: "Check more photos",
  open: (name: string, answer: string) => `${name}: ${answer}. Open the result`,
  summary: (real: number, ai: number, notSure: number, failed: number) =>
    [`${real} real`, `${ai} AI-generated`, `${notSure} not sure`, ...(failed ? [`${failed} not checked`] : [])].join(", "),
  unknownPreview: "This browser cannot show the photo before the check.",
  yourPhoto: "Your photo",
  footnote: common.canBeWrong,
};

export const camera = {
  title: "Take a photo",
  waiting: "Your browser may ask if this website can use the camera. Allow it to take a photo.",
  hint: "The models look at the part inside the frame.",
  take: "Take the photo",
  other: "Other camera",
  retake: "Take it again",
  use: "Check this photo",
  close: "Close",
  refused: "This website may not use the camera. Allow it in the settings of your browser, or choose a photo.",
  missing: "We found no camera on this device. You can choose a photo.",
  inUse: "Another app is using the camera. Close that app, then try again.",
  ended: "The camera has stopped. Check that it is connected, then try again.",
  unsupported: "The camera does not work here. You can choose a photo.",
  again: "Try again",
};
