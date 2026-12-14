# Handling sensitive input files

The report tool reads files from an input folder and writes masked copies
and a `report.md` to an output folder:

    python -m raeasy.report INPUT_DIR OUTPUT_DIR --synthetic

Guidance for running it on files that may contain personal data.

1. Keep input and output folders outside the repository, for example
   `D:\raeasy-intake\<run-id>\in` and `...\out`. Never commit them.
2. Use `--synthetic` only when the files really are synthetic or anonymized.
3. Do not use `--show-original` on files you plan to share.
4. Read `report.md` and the masked files before sharing them. Names are
   masked only after a cue phrase, and name masking is not claimed
   (see the ADRs in `docs/adr`).
5. `--delete-inputs` removes the input files once the output and report
   are written. It does not touch the output folder. Delete that by hand
   when you are done.
6. If you keep a run log, record counts and dates only. Never put file
   contents in it.

Limits: deleting files here does not remove copies held elsewhere, such as
email, chat tools, sync folders or backups. If real personal data arrives
by mistake, delete it at once and tell the sender.
