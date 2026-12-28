import { MOST_MEGABYTES } from "./check";

interface Question {
  question: string;
  /** Each text is one paragraph */
  answer: string[];
  link?: { to: string; text: string };
}

export const questions: { title: string; lead: string; groups: { title: string; questions: Question[] }[] } = {
  title: "Questions and answers",
  lead: "Short and honest answers to what people ask most.",
  groups: [
    {
      title: "The answer",
      questions: [
        {
          question: "How sure can I be?",
          answer: [
            "Not completely. The app can be wrong in both ways: it can miss an AI picture, and it can call a real photo AI. Even an answer with a high percentage can be wrong.",
            "The percentage says how sure our best model is. It is not a promise.",
          ],
          link: { to: "/how-it-works", text: "See how often it was right in our tests" },
        },
        {
          question: "Why does it say “Not sure”?",
          answer: [
            "The two models disagree, or our best model is not sure enough. Then an honest “Not sure” is better than a guess.",
            "If you have the original photo, try that one. A screenshot or a copy from a chat app has lost some of the details.",
          ],
        },
        {
          question: "Why did it get my photo wrong?",
          answer: [
            "The models learned from examples. If your photo looks very different from these examples, they make more mistakes. AI pictures that look like quick phone photos are often missed, and pictures from very new AI tools can be hard too.",
            "The models also see only the middle square of your photo. If the important thing is at the edge, cut the photo first, so that it is in the middle.",
          ],
          link: { to: "/how-it-works", text: "Read what the app cannot do" },
        },
        {
          question: "What are the coloured parts on my photo?",
          answer: [
            "After the answer, we cover one small part of the photo at a time and ask the model again. The coloured parts are the ones that changed the answer most when they were covered.",
            "They show what the model used. They do not prove that this part is fake. If no part was important alone, nothing is coloured.",
          ],
        },
        {
          question: "Can I use the result as proof?",
          answer: [
            "No, not alone. Use it as one hint. Also ask where the photo comes from, look for the original, and check if other sources show the same thing. Never blame a person only because of this app.",
          ],
        },
        {
          question: "Does it find small edits or changed faces?",
          answer: [
            "This is not what it was made for. The models learned to find pictures that were made completely by AI. A real photo with a small change can still get the answer “Real photo”. Videos are not possible.",
          ],
        },
      ],
    },
    {
      title: "Your photos",
      questions: [
        {
          question: "Which files work?",
          answer: [
            `JPG, PNG, WebP and HEIC, the format of iPhones. A photo can have up to ${MOST_MEGABYTES} MB and must be at least 256 x 256 pixels. Moving pictures and videos do not work.`,
            "You can check up to 10 photos at a time.",
          ],
          link: { to: "/check", text: "Check a photo" },
        },
        {
          question: "Who sees my photos?",
          answer: [
            "In the app, only you. No other user can open your checks. Both models run on our own server, so your photos do not go to another company, and we do not use them for training.",
          ],
          link: { to: "/privacy", text: "Read what we save and what we do not" },
        },
      ],
    },
    {
      title: "Your account",
      questions: [
        {
          question: "I forgot my password. What now?",
          answer: [
            "Use the recovery code that you saved when you created your account. With it you can set a new password. Then you get a new recovery code, because each code works only one time.",
          ],
          link: { to: "/forgot-password", text: "Set a new password" },
        },
        {
          question: "I lost my recovery code. What now?",
          answer: [
            "If you still know your password, log in and get a new code on the page “Account”. The old code then stops working.",
            "If you have lost both the password and the code, we cannot open your account again. We do not send emails, so there is no other way.",
          ],
          link: { to: "/account", text: "Go to your account" },
        },
        {
          question: "How do I delete everything?",
          answer: [
            "You can delete one check on the page “History”. On the page “Account” you can delete all your checks, or your account. If you delete your account, your name, email, checks and photos are all deleted. Nobody can bring them back.",
          ],
          link: { to: "/account", text: "Go to your account" },
        },
        {
          question: "Is it free?",
          answer: ["Yes. It is a student project. There is nothing to pay, and there are no ads."],
        },
      ],
    },
  ],
};
