# Release notes

Newest version at the top. The topmost section belongs to the version in `app/VERSION` and is published as a GitHub release after the build.

## 0.14.1 (2027-01-01)

**Corrected**
- A file downloaded in probe-ARC (.spotter.json) can now also be dropped into the analysis. spotter-ARC recognises it and creates the tender
  straight away, without the AI. Before, it was analysed like a tender document. If the title already exists, nothing is changed.
- If the AI server cannot be reached because its certificate is not trusted, the message now says so and names the setting.

## 0.14.0 (2027-01-01)

**New**
- The analysis now also accepts JSON files (.json) as tender documents, individually or inside a ZIP archive. The same applies to legal
  comments. Every value is read together with its full path, for example “Lots > 2 > Deadline”, and the source shows the section it comes from.

**Good to know**
- Empty values in a JSON file are left out. A damaged JSON file is reported as unreadable.
- “File from probe-ARC” in the overview works as before and only accepts files from probe-ARC.

## 0.13.0 (2026-12-31)

**New**
- Notes, custom text fields and the notes in the worklist of an analysis are now available in German and English. Whoever changes a text in
  one language overwrites the other version. Your own language model translates in the background and catches up on what is left over
  without a connection.
- Under “Translations”, every translation is listed with source, direction, time, model, prompt version and person.

**Good to know**
- Titles, clients, names of fields and departments, options, and everything the AI wrote are not translated.

## 0.12.0 (2026-12-31)

**New**
- The whole application is now available in English as well, including the analysis. The button “EN” or “DE” in the header switches the
  language, and the browser remembers the choice.

**Good to know**
- Evaluations and management reports stay in the language in which they were written.
- The documentation on GitHub, including these release notes, is now in English.

## 0.11.2 (2026-12-31)

- Nothing changes in how the app is used. In the source code, every data field now says what it means. The data catalogue of KIMS-F14
  reads it from there.

## 0.11.1 (2026-12-30)

- A notice at the top of every page now says that spotter-ARC is a prototype and that user-centred tests are under way.

## 0.11.0 (2026-12-30)

**Security**
- App and extractor now run on hardened base images (Docker Hardened Images). They lack a shell and Debian's package management (apt),
  which leaves attackers fewer tools. Python's pip is still included in the base image.
- Both images run without root rights by default, also outside the cluster.

**Good to know**
- Nothing changes in how the app is used, and stored data is kept in the cluster.
- Anyone starting the app with Docker themselves has to release the data folder for the new user once (see README).

## 0.10.0 (2026-12-30)

**New**
- “File from probe-ARC”: upload a file downloaded in probe-ARC (0.16.0 or later), and the tender is created with client,
  submission deadline, volume, note and a link to the management report. If the title already exists, the existing entry opens and nothing is changed.

## 0.9.0 (2026-12-24)

**Changed**
- spotter-ARC opens without a sign-in again, including the analysis area. Stored data is kept.
- “View as” is available to everyone for trying out the rights of the test users.

**Good to know**
- Anyone who can reach the address can read, change and delete everything, including evaluations and legal comments.
- The sign-in can be switched on again with one setting (see README).

**Fixed**
- Other websites can no longer change anything in the overview through a user's browser. Previously this only applied to the analysis.

## 0.8.0 (2026-12-23)

**New**
- Risk traffic light in the table: every evaluated tender shows its contract risk in red, yellow or green. Without a complete review
  there is no green.
- “Why red?” in the details names the topics, clauses and thresholds found, plus missing parts of the review.
- New admin page “Risk traffic light”: risk levels, topics that always count, and thresholds, with a preview before saving. Everyone may
  view the rules, only the admin may change them.
- Evaluations are now attached to their tender. Documents can be uploaded directly from the details, the table shows running
  evaluations, and the details show summary, critical clauses and open bidder questions.
- The page of an evaluation shows the traffic light and the responses of the departments.
- Data from probe-ARC can be taken over with one command (see README); existing data stays unchanged.

**Changed**
- The management report always shows the current state of the evaluation. Reports stored earlier remain readable at their link.
- “Responsible” is no longer in the table but in the details. The admin area has tabs.

**Good to know**
- Evaluations from 0.7.0 and probe-ARC only get a traffic light after a new upload.
- The topics and thresholds are starting values and have not yet been agreed with Legal.

## 0.7.0 (2026-12-23)

**New**
- The analysis from probe-ARC is now an area of spotter-ARC, with the same sign-in: upload documents, classify as RFI or RFP,
  contract risks, bidder questions, management report, opportunity file and chat with the documents.
- An evaluated tender goes straight into the overview with “OK”.
- Rights apply here too: “View only” reads evaluations and asks questions in the chat, “View and create” evaluates documents, and only the
  admin may change prompts and delete.
- Management reports can only be read after signing in.

**Good to know**
- Data from probe-ARC has not been taken over yet. probe-ARC keeps running for now.
- New in the image: packages for uploads, Word files, calls to the AI and Langfuse. Reading the files runs in a second image
  with its own SBOM.

## 0.6.0 (2026-12-22)

**New**
- Sign-in with name and password. Nothing can be read without signing in.
- The admin assigns passwords to the test users. “View as” is only available to the admin.
- Rights now also apply to tenders: “View only” reads and answers for its own department, “View and create” also edits
  tenders, and only the admin may delete.
- Other systems need their own key to create tenders.

**Required before the update**
- Create the admin password as the secret `spotter-arc-auth` in the cluster (see README), otherwise nobody gets in.

## 0.5.0 (2026-12-22)

**New**
- An SBOM is created automatically for every build, which is a list of all packages in the image with version and licence.
- Release notes and SBOM are published as a GitHub release for every version.

**Fixed**
- On phones, the details are no longer cut off at the bottom, and “Save” can be reached inside the box without scrolling.
- Known vulnerabilities in the library starlette closed by updating it.

**Internal**
- Code split up by area and duplicates removed. Usage, API and stored data stay the same.

### All features as user stories

As of 0.5.0, worded as if they were being commissioned.

**Keeping track of tenders**
1. As the bid team I want to see all discovered and evaluated tenders in one table, so that everyone has the same information.
   - Visible are title, client, status, date of discovery, phase, responses, submission deadline, volume and responsible people.
2. As a user I want to filter by status, so that I only see what is currently due.
   - Filters: Current, Discovered, Under evaluation, Decided, All, each with its number. “Current” is the default.
3. As a user I want to search, so that I find a tender quickly.
   - The search covers title, client, source, responsible people, note, phase and custom fields.
4. As a user I want to sort by every column, so that I have important things at the top.
   - The default is the submission deadline, and empty values are always at the bottom.
5. As the responsible person I want to recognise approaching deadlines immediately, so that I miss no submission.
   - The table shows the remaining days and highlights deadlines within the next 7 days, except for No-Bid.

**Maintaining tenders**

6. As a user I want to create, view and change tenders, so that the overview stays up to date.
   - Only the title is mandatory. The link to the tender can be opened directly.
7. As a user I want to delete a tender without doing so by accident.
   - Only the second click deletes.
8. As the bid team I want to set the status Discovered, Under evaluation, Bid or No-Bid, so that the decision is recorded.
9. As the bid team I want to set the phase Forming, Storming, Norming or Performing for every tender, so that it is clear how far the cooperation has come.
   - The phase is independent of the status.
10. As a new user I want the phases explained, so that I use them correctly.
    - The explanation is above the table and in the details.

**Transparency across departments**

11. As a department I want to report “Bid” or “Decline” for every tender, so that the other department knows our position.
    - Without an answer it says “Open”. The answer is saved immediately and can be withdrawn.
12. As a user I want to see the answers of both departments in the table, so that I do not have to ask.
13. As a department I want only ourselves or the admin to change our answer, so that it is reliable.

**Administration**

14. As the admin I want to give the two departments real names, so that everyone recognises them.
    - The names are only in the stored data, never in the code or image.
15. As the admin I want to create, change and delete custom fields, so that the table suits our process.
    - Types: text, number, date, yes/no, selection. For each field you can set whether it appears in the table.
16. As the admin I want to create test users, assign them to a department and give them the right to “view” or “create” for fields, so that I can try out rights.
    - “View as” switches the user. This is not a sign-in yet and protects no data.

**Usage and operations**

17. As a user I want to use the application on a phone as well, so that I can look things up on the go.
18. As a new user I want to see marked examples at the first start, so that I understand the table.
    - All examples can be removed with one click.
19. As another system I want to create tenders through an API, so that nobody has to retype them.
    - `POST /api/tenders`, only `title` is mandatory.
20. As operations I want every change to be tested, published as an image and rolled out through Argo CD, so that updates arrive without manual work.
21. As operations I want release notes and an SBOM for every version, so that I know what has changed and what is in the image.

## 0.4.3 (2026-12-22)

- Favicon in the style of firefly-ARC.

## 0.4.2 (2026-12-22)

- Eye as favicon.

## 0.4.1 (2026-12-22)

- The four phases are explained above the table and in the details.

## 0.4.0 (2026-12-22)

- For every tender, two departments report whether they want to bid or decline. The admin assigns the real names.
- Helm chart and Argo CD application: every new build is rolled out automatically.

## 0.3.0 (2026-12-21)

- Look of app-portal, spotlights in the background removed.
- The image is tested automatically and uploaded to Docker Hub.

## 0.2.0 (2026-12-21)

- Table of tenders with status, filter, search and the phases Forming, Storming, Norming and Performing.
- Admin view for custom fields and test users.
