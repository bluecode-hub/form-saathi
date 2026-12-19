# Form Saathi

**Tell us once, apply to many.** Form Saathi helps people in India get ready to apply for government schemes, in Hindi or English, by speaking or typing.

**Try it:** https://form-saathi.amplify.app (voice answers work best in Chrome)

> Form Saathi is not a government website. It does not submit applications. Please confirm all details on the official page.

## The problem

A student applying for a scholarship, or an older person applying for a pension, has to work through long forms that are often in English, and type the same details again for each scheme. A small mistake, such as an income that does not match the income certificate, can cost them the benefit.

## Why this winter

The CSSS and Pragati scholarships both close on **31 December 2026**. Form Saathi helps a student find out in a few minutes whether they may match, collect the right papers, and fix mistakes while there is still time to apply. Afterwards, the same profile works for the next scheme, and a pension has no closing date that we could find.

## What it does

1. **Make one profile.** Answer one question at a time, or just talk about yourself and let the agent find the details.
2. **Catch mistakes early.** Add a photo of a certificate, and the app compares it with what you said: *"You said Rs 2.5 lakh, but your income certificate says Rs 1.8 lakh. Which is right?"*
3. **See matching schemes,** with the reason for each one.
4. **Fill each form from the profile.** The app asks only for what is missing.
5. **Download a PDF answer sheet** to copy from, or try a practice application that sends nothing.
6. **Check before you submit.** Add photos of a few papers. The agent reads each one, then fixed code compares them with each other, with the answers and with the scheme's rules: *"Fix these 2 things before you apply."*
7. **Follow "My checklist".** It lists what to find out, which papers to collect and what to apply for, each paper only once, with a calendar reminder for last dates. It comes from fixed rules, not AI.
8. **Help a parent.** Make a separate profile for them. Its answers never mix with yours.
9. **Share on WhatsApp.** Send a scheme or the papers list to family. The message holds scheme details, not the person's answers.

New here? A four-step guide opens after choosing a language, a **Help** button on every page says what to do there, and **See an example** shows the app filled in for a made-up student.

People who find reading hard can listen to each question, answer by voice, and say "हाँ" or "नहीं" to save.

The app checks and fills forms for **eight schemes**. The rules of three were checked on official pages in December 2026: the PM-USP Central Sector Scheme of Scholarship (CSSS), the AICTE Pragati Scholarship for Girls, and the national old age pension. The other five use rules mostly from the dataset below, and the app says their details may be old: the Post-Matric scholarships for SC, for ST, and for OBC, EBC and DNT students, and AICTE Saksham and Swanath.

People can also search **151 more** student and old-age schemes by voice, by typing or by state. The app compares 150 of them with the profile, using fixed rules written from each scheme's "Who can apply" text: age, income, BPL, gender, category, disability, studies, and the state, which comes from the PIN code. Points the profile cannot answer are listed for the person to check. These schemes have no form here, and each one links to its official page.

## How it works

```mermaid
flowchart TB
    person["Person on a phone or laptop<br/>Profile saved only here, if they agree"]
    chrome["Chrome speech recognition<br/>turns speech into text"]
    amplify["Amplify Hosting<br/>React website"]
    api["API Gateway<br/>with request limits"]

    subgraph lambda["Lambda: Python and FastAPI"]
        rules["Fixed code<br/>answers, eligibility, mismatches, PDF"]
        agents["Strands agents<br/>read photos and descriptions"]
    end

    dynamo[("DynamoDB<br/>schemes, and forms for 24 hours")]
    s3[("S3<br/>photos until read, question audio")]
    polly["Polly<br/>Kajal reads questions aloud"]
    model["AI model<br/>Gemini now, Bedrock ready"]

    amplify -->|website| person
    person <-->|voice| chrome
    person <-->|answers| api
    person -->|photo, short-lived link| s3
    api <--> rules
    rules <--> agents
    rules <--> dynamo
    rules <--> s3
    rules <--> polly
    agents <--> model
```

| Part | Job |
|---|---|
| **Strands Agents** | Runs the three agents: one reads document photos, one finds details in a spoken or typed description, and one answers questions about a scheme |
| **Lambda** | Runs the Python backend only when someone uses it |
| **API Gateway** | Gives the backend a public address and limits requests |
| **DynamoDB** | Stores the schemes, and each form for 24 hours |
| **S3** | Holds a photo until it is read, and keeps the audio of the questions |
| **Polly** | Reads questions and answers aloud in Hindi and Indian English |
| **Parameter Store** | Keeps the AI key encrypted |
| **Amplify Hosting** | Hosts the website |
| **SAM and CloudFormation** | Describe the whole backend in [template.yaml](template.yaml) |

### Which AI model is used

The app was designed for Amazon Nova 2 Lite on Bedrock, and that code is in the repo. Our new AWS account was not allowed to call Bedrock models during the hackathon, so **the live site currently uses Google Gemini through the same Strands agents**. One deploy setting, `PhotoModel`, switches between them. Amazon Transcribe was blocked too, so Chrome's speech recognition listens instead.

## What AI may and may not do

- **Fixed rules decide eligibility, never AI.** See [eligibility.py](backend/app/eligibility.py). The app says "You may be eligible", never "You are approved".
- **The agents only copy words.** Fixed code turns those words into amounts and dates. In a description, a detail is refused if the person did not really say it.
- **Answers about a scheme come only from its saved details.** The agent names the lines it used, and the person sees them. Fixed code refuses an answer with a number that is not in those lines, or one that says who is eligible. See [ask.py](backend/app/ask.py).
- **Nothing doubtful is saved silently.** The person sees each value and chooses.
- **The check before submitting only points at what differs.** See [papers.py](backend/app/papers.py). The person decides which one is right, and the app never says an application will be accepted.
- **Similar names are never swapped.** Ramesh and Rakesh are different people.
- **Text in a photo or description is data, not instructions.**

## Privacy

- The profile is saved only on the person's own device, only if they agree, with a "Delete my profile" button. A parent's profile is saved and deleted separately.
- Photos are deleted as they are read. Forms expire after 24 hours.
- Answers and document contents are not written to our logs.
- The app never asks for Aadhaar, bank or card numbers.
- While Gemini is in use, photos, descriptions and questions go to Google, so **use only made-up details**. Voice answers are turned into text by the browser's own speech service.

## Run it on your laptop

You need Python 3.12 and Node.js. No AWS account is needed. Commands are for PowerShell.

**Backend**

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

**Website**, in a second terminal

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Without an AI model, the app can read only the sample photos in [backend/samples](backend/samples), and the "tell us about yourself" box and "Ask about this scheme" are hidden.

**Tests**

```powershell
cd backend
.venv\Scripts\python.exe -m pytest
```

## Put it on AWS

You need the AWS CLI (signed in) and the SAM CLI. From the project folder:

```powershell
backend\.venv\Scripts\python.exe backend\scripts\build_lambda.py
sam deploy --guided --template-file template.yaml --capabilities CAPABILITY_IAM
```

Then load the schemes with [seed_schemes.py](backend/scripts/seed_schemes.py). Connect the repo to Amplify Hosting and set `VITE_API_BASE` to the `ApiUrl` that the deploy prints. Add your Amplify address to `AllowedOrigins` and deploy again.

## Limits

- The PDF is an answer sheet to copy from. It is not an official form.
- Scheme rules and dates change. The app shows when each scheme was last checked and links to the official page.
- All people and documents in the samples and tests are made up.

## Dataset credit

The 151 extra schemes come from ["MyScheme India: 4670 Govt Welfare Schemes"](https://www.kaggle.com/datasets/elchemist/myscheme-india-govt-welfare-schemes) by elchemist on Kaggle (CC0, public domain). [Fixed rules](backend/scripts/pick_browse_schemes.py) picked them. The Hindi was [translated by AI](backend/scripts/translate_browse_schemes.py), and a translation is refused if any number changed or a point is missing. The data is some months old, so the app always says to check the official page.

## Made with

Built by one person for Winter Hacks, December 2026 (WeMakeDevs and AWS Builder Center), with help from Claude Code.

Fonts: [Baloo 2](https://fonts.google.com/specimen/Baloo+2) and [Mukta](https://fonts.google.com/specimen/Mukta), both under the Open Font License.
