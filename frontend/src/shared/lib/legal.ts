/**
 * Terms and privacy text. Every statement describes what the code does today: when behaviour
 * changes, change it here in the same commit. TODO(owner): legal review, and the operator's name
 * before public launch.
 */

export interface LegalSection {
  heading: string
  points: string[]
}

export interface LegalText {
  updated: string
  intro: string
  sections: LegalSection[]
  links?: { label: string; href: string }[]
}

export const privacy: LegalText = {
  updated: '29 December 2026',
  intro:
    'Zeno is an early version of a smart companion for staying organised. This page says what it keeps, what leaves it and how to remove your data.',
  sections: [
    {
      heading: 'Analytics and how you found Zeno',
      points: [
        'Without asking, Zeno counts visits and signups by where they came from: the campaign tags in the link and the referring site’s domain. These counts are dated to the day and not linked to an account. To count a visitor once a day, your IP address and browser name are combined into a one-way code that changes daily; neither is stored.',
        'Only if you accept: the first and latest source are kept in your browser for 90 days and linked to your account under a code, not your name, along with which pages you open and which kinds of action you take. Never what you say or write, amounts or titles. It is kept for up to 13 months.',
        'Whatever you answer, the people who run Zeno see totals of how companion requests ended (done, asked back, undone or failed) and whether AI calls worked, never what you said.',
        'You can change your answer in Settings, which deletes what was kept under your code. A browser Global Privacy Control signal counts as a refusal.',
      ],
    },
    {
      heading: 'What Zeno keeps',
      points: [
        'Your account: email, name and nickname, country, timezone, currency and settings. Your password is stored only as a salted scrypt hash.',
        'What you add to your planner, including tasks, events, habits, health entries, money, people, notes, mood and journal.',
        'What you type or say to the companion, as text, with the actions the AI suggested and the actions Zeno took.',
        'Counts of AI calls and voice seconds, to apply limits and spot failures.',
        'When the app hits an error: the error message with quoted text, addresses and long numbers blanked, and the page it happened on.',
        'A bug report or idea you send by saying or typing “report a bug” or “send feedback”. The team reads its text, without your name.',
        'Zeno does not save your audio. A recording is measured, sent to be transcribed and discarded when the request ends.',
      ],
    },
    {
      heading: 'What is sent to Sarvam AI',
      points: [
        'Speech and language processing is done by Sarvam AI. If you turn on the wake phrase, it is detected on your device and nothing is sent until it is heard; the recording sent then includes the few seconds just before it. Zeno then answers aloud and keeps listening for a follow-up: during that conversation, whatever the microphone hears, including other people nearby, is sent without the phrase. The replies it reads out are sent to Sarvam to be translated and turned into speech. Your recordings are sent to it to be turned into text, and your messages are sent to it to work out what you want.',
        'With a message, Zeno also sends your name or nickname and a summary of your planner, such as upcoming blocks and tasks, habits, bills, events, today’s spending, water and steps, the names of people, goals, lists, books and meals, and the recent messages of that conversation.',
        'Saved journal entries, notes and moods are not part of that summary. Anything you say or type yourself is sent, including a dictated journal entry.',
        'Sarvam’s published privacy policy (updated 29 July 2026) says API content is kept for 30 days by default, may be used to train its models unless the account holder opts out, and may be processed outside India, including in the United States and the European Union. It also says content handled for business customers is governed by separate agreements.',
        'We have switched off model training for Zeno’s Sarvam account.',
      ],
    },
    {
      heading: 'Other services, cookies and logs',
      points: [
        'Zeno runs on Vercel and keeps its database with Neon, both in Singapore. Both process your data on Zeno’s behalf.',
        'If you allow location for the weather, Zeno’s server rounds it to about 11 km and sends that to Open-Meteo. Your location is not saved.',
        'One essential cookie keeps you signed in, for up to 30 days. Your light or dark theme choice is kept in your browser.',
        'No advertising and no third-party trackers. Analytics is Zeno’s own and stays in its database.',
        'Server logs record the request, its result and timing, not its contents. The web server may also log your IP address.',
      ],
    },
    {
      heading: 'Who can see it',
      points: [
        'Other users cannot see your data. It is not end-to-end encrypted, so whoever operates the server and database is technically able to read it.',
        'We do not sell your data.',
      ],
    },
    {
      heading: 'Keeping and deleting',
      points: [
        'Data is kept while your account exists. Many items you delete inside the app are only hidden, and remain until your account is erased.',
        'Deleting your account signs you out everywhere at once. Your data is permanently erased 90 days later. AI call counts remain, no longer linked to you.',
        'Database backups made before the erasure can still contain your data until those backups are removed.',
        'You can download your data or delete your account from your profile.',
      ],
    },
    {
      heading: 'Age',
      points: ['Zeno is for people aged 16 and over.'],
    },
  ],
  links: [{ label: 'Sarvam AI privacy policy', href: 'https://www.sarvam.ai/privacy-policy' }],
}

export const terms: LegalText = {
  updated: '29 December 2026',
  intro: 'By creating an account you agree to these terms. Please also read the Privacy Policy.',
  sections: [
    {
      heading: 'The service',
      points: [
        'Zeno is an early version, provided as it is. It can change, stop working or lose data, so keep your own copy of anything important.',
        'Do not rely on Zeno for anything critical: reminders and nudges appear only while Zeno is open, and are otherwise waiting when you next open it.',
        'Voice use is limited each day (the day resets at midnight UTC) and requests are limited each minute.',
      ],
    },
    {
      heading: 'AI and advice',
      points: [
        'The companion is an AI. It can mishear or misunderstand, so check what it changed. Most changes can be undone.',
        'Health and money features are for tracking only. They are not medical, financial or other professional advice.',
      ],
    },
    {
      heading: 'Your account',
      points: [
        'You must be 16 or over and keep your password to yourself.',
        'What you put into Zeno stays yours. You allow Zeno to process it to run the service, as the Privacy Policy describes.',
        'Do not use Zeno to break the law, to store other people’s private information without a right to, or to get around its limits or security. Accounts that do may be closed.',
        'You can delete your account at any time.',
      ],
    },
  ],
}
