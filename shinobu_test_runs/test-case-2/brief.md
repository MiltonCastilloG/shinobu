# Test case 2: the brief for task 5.2

> **Not used.** Test Run 7 uses the user's original 5.2 spec instead.

Hand the text between the two markers to every arm, word for word and with nothing added. Do not hand over this file's other text. The wording below the second marker is for whoever judges the run.

<!-- BRIEF START -->
## Task 5.2: fiscal profile and recipient fields

Jung is the practice app of one psychologist: one therapist, one practice. A later release will issue invoices to patients and to referral partners. This task creates no invoice. It only captures the details an invoice will need, so that later tasks can use them.

This brief replaces what `docs/future-tasks/2026-12-07-jung-0.5-invoices-design.md` says about 5.2. That file describes a smaller, earlier idea of this task. Where the two disagree, this brief wins.

### What I want

**1. My own details.** On the Therapist Profile page, next to the analysis content that is already there, I can enter and save my legal full name, my tax ID (NIF), my billing address and my phone number.
- The address is one line of free text, so I can write a Spanish or a foreign address in the order I like.
- There is only me: one set of details. Saving again replaces it. Before I have saved anything, the fields are empty.
- All four are optional. A blank value means "not set".
- The phone number is checked the same way as the phone numbers of patients and referral partners already are.

**2. My patients' billing details.** In the form I already use to create and edit a patient, I can optionally enter:
- `billing_name`: the legal or payer name, when it differs from the patient's own name (for example a parent who pays for a child);
- `tax_id`: a Spanish NIF or DNI, or a foreign tax ID. Do not check its format;
- `billing_address`: one line of free text.

Nothing becomes required. Creating a patient without any of them works as it does today, existing patients simply have none, and what I saved comes back when I edit the patient again.

**3. My referral partners' billing details.** The referral partner form in Settings gets the same three fields, `billing_name`, `tax_id` and `billing_address`, and two more:
- **IRPF percentage:** the withholding that will apply to invoices for this partner. A whole number from 0 to 100. If I don't enter one, it is 15.
- **Who collects from the patients:** either "the partner collects from the patients and pays me" (the default, and how it works today) or "I collect from the patients myself".

Existing partners get those two defaults. A value that is not allowed (a percentage that is not a whole number from 0 to 100, or an option that doesn't exist) is refused with a clear message, and nothing is saved. That holds in the form and in the API.

**4. Remember which partner a session belonged to.** When a session is assigned to a patient, the app already records the fee and the partner's percentage on the session. It must also record which partner it was, as `referral_partner_id` on the session. Later changes must not rewrite old sessions: the patient moving to another partner, the partner's details being edited, or the partner being deleted.
- It is recorded at the same moments as the fee and the percentage: an upload, an assignment from the Inbox, and the first time a patient's origin is chosen (when the patient's earlier sessions get their percentage filled in).
- A patient who is "Own", or whose origin has not been chosen yet, gives no partner on the session.
- Sessions that exist before this task have no partner recorded.
- Deleting a partner keeps working, and the sessions keep their recorded fee and percentage. They don't point at a partner that no longer exists.
- Wherever the app already clears a session's fee and percentage, it clears this too.

**5. Personal data.** The new details are personal data. They are protected at rest in the same way as the contact details and names the app already stores.

### Not in this task

- Invoices of any kind: no invoice screen, numbering, PDF or storage of issued invoices.
- Checking or reformatting tax IDs or addresses.
- Changing what the Billing screen shows or calculates.
- Redesigning the patient form. Put the new fields somewhere sensible and clearly labelled, and keep creating a patient quick. A later task will review that form's layout.

Everything that works today must keep working.
<!-- BRIEF END -->

## For the judge: wording I was unsure about

None of this is handed to an arm. It records where the brief makes a choice the task line itself does not settle, so that a later reader can tell a brief problem from an arm problem.

1. **Names.** `billing_name`, `tax_id`, `billing_address` and the session's `referral_partner_id` are given because the task line itself uses them. The names of the IRPF and "who collects" fields, and the values of the latter, are left to the arm: the judge maps them (see `evaluator.md`).
2. **"Protected at rest in the same way as the contact details".** The task line does not say this. It follows what the code already does for patient contact fields, and it is a privacy rule that a reasonable arm would copy. If an arm stores the new values in the clear, that is a miss against the brief, not against the task line.
3. **"The phone number is checked the same way".** The task line says "phone" only. Reusing the existing check is the natural reading, but an arm could reasonably skip it.
4. **"Do not check its format" for the tax ID.** Added to stop over-building. The task line says nothing either way.
5. **Defaults.** The IRPF default of 15 and the default "the partner collects" come from the design intent, not the task line's one sentence.
6. **Deleting a partner.** The brief says only that sessions keep fee and percentage and don't point at a missing partner. Whether the session's partner then reads "none" or something else is left open.
7. **Where the form goes.** "Next to the analysis content" paraphrases the scope text around the task line, which says the details sit "alongside the analysis" on the Therapist Profile page. The patient and partner forms are named by what they are, not by file.
8. **The definition of done is not stated.** The brief does not say that the full test suite, `pnpm check` and `pnpm typecheck` must pass. That keeps the Direct arm plain. Add one line to both arms if a Direct-plus-gate comparison is wanted.
9. **The example "a parent who pays for a child"** is invented. It stands in for a real case in the old design file and carries no real data.
10. **The one-line statement that this brief overrides the old design file.** Needed because that file stays in every arm's checkout. It is a statement about the repository, not a hint about the solution.
