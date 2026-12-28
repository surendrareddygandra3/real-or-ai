export const welcome = {
  title: "One of these people does not exist.",
  question: "Which photo is real? Tap it.",
  right: (seconds: number) =>
    seconds < 60
      ? `Right in ${seconds} ${seconds === 1 ? "second" : "seconds"}. Both our models agree with you. Now try a photo of your own.`
      : "Right. Both our models agree with you. Now try a photo of your own.",
  wrong: "That one was made by AI. Both our models saw it. Now try a photo of your own.",
  start: "Check your own photo",
  firstFace: "A smiling person with grey hair and glasses",
  secondFace: "A smiling person with a moustache and glasses",
  proofTitle: "It says so when it is not sure",
  proofText: "This is what happened with 100 everyday pictures that our models had never seen before.",
  proofRight: "Right answer",
  proofNotSure: "“Not sure”",
  proofWrong: "Wrong answer",
  proofPicture: (right: number, notSure: number, wrong: number) =>
    `100 small frames: ${right} right, ${notSure} not sure, ${wrong} wrong`,
};
