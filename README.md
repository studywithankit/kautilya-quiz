# Kautilya bilingual Telegram quizzes

GitHub Actions publishes the Hindi-first quiz bank on both Telegram channels. The runner does not need a PC or any local credentials.

| Channel | Daily slots in India | Secret for destination |
| --- | --- | --- |
| Science | Hourly from 07:00 to 21:00 | TG_CHAT_SCIENCE |
| SSC, Railway and GK | Every 30 minutes from 07:00 to 21:30 | TG_CHAT_SSC |

Both profiles rotate through the shared subject list. Each batch has 20 polls spaced 20 seconds apart. The 08:00 slot prefers Current Affairs. The bank is static, including current affairs, and machine translations need editorial review.

The workflow checks each half hour a few minutes after the boundary and again 15 minutes later. GitHub can delay or skip scheduled jobs. Late runs publish only the current slot. The runner reserves each channel's slot and question hashes on main before sending. This prevents duplicate batches on retries but an interrupted delivery can leave a partial batch. The 30-day question history is per channel. The first cloud run starts a new history.

The Telegram bot token lives in the TG_TOKEN Actions secret. The workflow requires contents write access for state commits. Set the repository variable DRY_RUN to 1 to pause publishing. Manual runs use the same time windows and duplicate checks.

Run `python verify.py` for offline validation. Never commit credentials or session files.
