"""
- record_response(reminder_id, taken: bool): updates medication_reminders.status
- recompute_adherence(patient_id): rolls up recent medication_reminders into
  an adherence_scores row (adherence_pct over trailing period). Run
  periodically by app.jobs.scheduler and also on-demand before a patient's
  next pre-visit summary is generated, so rag_service can include it in
  context.
"""
# TODO: implement

