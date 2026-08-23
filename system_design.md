# System Design Write-up

## 1. Double-booking prevention

The source of truth is a Postgres partial unique index on
`appointments(doctor_id, slot_start) WHERE status != 'cancelled'`
(`uq_doctor_slot_active`), not an application-level check. Two concurrent
requests for the same slot both pass the availability check in
`generate_available_slots`, but only one `INSERT` succeeds; the other
hits an `IntegrityError`, which `booking_service.hold_slot` catches and
turns into a 409 ("This slot was just taken - please pick another"). A
cancelled appointment doesn't count toward the constraint, so the slot
becomes bookable again the moment it's freed.

## 2. Slot-hold mechanism

The unique constraint alone would let a patient spend two minutes on the
symptom form only to fail at the final confirm step. Booking is
therefore two-phase: `POST /appointments/hold` inserts a row with
`status=held` and `held_until = now() + SLOT_HOLD_MINUTES` (5 minutes by
default, `settings.slot_hold_minutes`); the symptom form and pre-visit
AI summary happen while that hold exists; `POST /appointments/{id}/confirm`
flips it to `confirmed` only if the hold hasn't expired. If it has,
`confirm_booking` cancels the row and returns a 409 rather than silently
confirming a stale hold. A scheduled job, `expire_stale_holds`, runs
every minute and cancels any hold past `held_until` that the patient
never returned to confirm - this is what actually frees the slot for
other patients; the check inside `confirm_booking` is a synchronous
backstop for the narrow race where a hold expires in the few seconds
between the minute-interval job runs.

## 3. Doctor leave conflict handling

`POST /admin/doctors/{id}/leave` writes the leave row, then calls
`handle_doctor_leave` synchronously in the same request (not queued) so
the admin sees the impact immediately. It finds all `confirmed`
appointments for that doctor on that date, cancels each, and writes a
`notification_log` row per affected patient (`event=leave_conflict,
status=retrying`). Cancellation reuses the same calendar-cleanup and
notification path as a manual patient cancellation, so it's
indistinguishable to the patient on their calendar and inbox.
`generate_available_slots` also checks `DoctorLeave` before generating
slots, so the whole day disappears from future booking immediately.

## 4. Notification and LLM failure handling

Every side effect that can fail independently of the core write - email,
calendar sync, LLM calls - follows the same shape: **the primary record
is always saved first**, and the fallible step is logged with a status
column rather than blocking the response.

- Emails: every send-worthy event (`booking_confirm`, `cancellation`,
  `leave_conflict`, `triage_alert`) writes a `notification_log` row with
  `status=retrying` at write time. A scheduler job
  (`retry_failed_notifications`, every 5 minutes) attempts delivery,
  bumping `retry_count` on failure and moving the row to a terminal
  `failed` state after 5 attempts so it surfaces for manual review
  instead of retrying forever.
- LLM calls: `llm_service` never raises past its caller - any Groq
  failure returns `{"status": "failed"}`. The calling route always saves
  the underlying record (symptom form, or post-visit note +
  prescription) regardless, and marks the *summary* row
  `llm_status=pending_retry`. A second scheduler job
  (`retry_failed_llm_calls`, every 10 minutes) re-runs the original
  prompt from the source data still on the appointment, and on success
  re-triggers the same downstream effects a first-try success would have
  (RAG embedding, the high-urgency triage check) so a delayed success
  isn't a second-class path. Medication reminders are scheduled from the
  doctor-entered prescription directly, independent of LLM success,
  since the prescription itself isn't AI-generated.
- Calendar sync: `create_event`/`delete_event` are best-effort per user -
  a patient who hasn't connected Google Calendar doesn't block the
  doctor's event, and any Calendar API failure is swallowed and logged.

## 5. Standout features (brief rationale)

- **Urgency-driven triage**: a `High` urgency result from the pre-visit
  LLM call isn't just displayed - `on_urgency_determined` checks for an
  earlier same-day slot with the same doctor and logs an immediate
  `triage_alert` to the doctor, rather than waiting until the scheduled
  visit. The earlier slot is suggested back to the patient but never
  auto-applied; that stays the patient's decision.
- **RAG longitudinal memory**: post-visit summaries are embedded
  (`all-MiniLM-L6-v2`, 384-dim, stored via pgvector) and keyed by
  patient. Before generating a pre-visit summary, `rag_service` embeds
  the current symptoms and retrieves the patient's top-3 most similar
  past visits by cosine distance, injecting them as prompt context.
  pgvector was chosen over a separate store (FAISS) to avoid a second
  stateful service for a project this size - per-patient retrieval
  volume is small enough that an in-database cosine query is fast at any
  realistic scale here.
- **Calibration/accountability loop**: after each visit, the doctor
  confirms or overrides the AI's predicted urgency
  (`POST /visits/{id}/confirm-urgency`), writing an `agreed: bool` row.
  `compute_agreement_rates` groups these by predicted urgency level and,
  on every admin dashboard load, flags any group with ≥3 samples and
  <70% agreement for review - turning "we used an LLM" into a monitored,
  falsifiable claim rather than a black box.