# Kautilya bilingual Telegram quizzes

GitHub Actions publishes the Hindi-first quiz bank on both Telegram channels. The runner does not need a PC or any local credentials.

| Channel | Daily slots in India | Secret for destination |
| --- | --- | --- |
| Science | Hourly from 07:00 to 21:00 | TG_CHAT_SCIENCE |
| SSC, Railway and GK | Every 30 minutes from 07:00 to 21:30 | TG_CHAT_SSC |

Both channels can use all 15 subjects. A scheduled quiz has four rounds of five polls, spaced 20 seconds apart. Students can keep their own score. Hindi appears first and English second. Decimal digits use 0–9. Short explanations are in the poll and longer ones appear in a hidden reply. The bank is static, including current affairs, and machine translations need editorial review.

The workflow checks each half hour a few minutes after the boundary and again 15 minutes later. GitHub can delay or skip scheduled jobs. Late runs publish only the current slot.

## Subject coordination

At 08:00 the Current Affairs preference alternates by IST date. Every selection excludes both channels’ latest subjects, recent starts and active reservations, including at the half-hour. The rotation favors larger pools in proportion to the batches available. A question stays out of the same channel for 30 calendar days. The other channel excludes questions from today and yesterday. See OWN_DAYS and CROSS_DAYS in rotation.py. The scheduler defers a batch if it cannot find 20 eligible questions. This protection covers coordinated publishers and cannot control unrelated manual posts.

The Git ref on main is the shared reservation record. A publisher reads the latest history, reserves subjects and question hashes together, then pushes a single fast-forward commit before sending anything. Concurrent writers must re-read and select again. The runner records poll message numbers and delivery status without chat IDs, user answers or tokens. A 25-minute lease recovers abandoned work for later slots. Never replay an ambiguous Telegram submission. A partial delivery can leave a slot incomplete. An unavailable history or outdated publisher stops publication.

The Telegram bot token lives in the TG_TOKEN Actions secret. The workflow requires contents write access for state commits. Set the repository variable DRY_RUN to 1 to pause publishing. Manual runs use the same time windows and duplicate checks.

Run `python verify.py` for offline validation, `python verify.py --extended` for 65 simulated days and `python test_ledger.py` for concurrent reservations in disposable local repositories. Never commit credentials or session files.
