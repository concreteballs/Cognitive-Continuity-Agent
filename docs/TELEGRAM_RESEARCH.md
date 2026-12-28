# Telegram research adapter

## Purpose and current scope

agent/telegram_collector.py is an optional, standalone MTProto collector. It is intentionally not registered as a GitHub Actions worker tool. It is designed for narrowly scoped research from specifically named sources where the operator has confirmed access rights and obtained the required individual permissions.

It currently supports:
- one to five explicitly named chats/channels per run;
- at most 250 history messages requested per source per run (a project safety cap, **not** a Telegram policy threshold or a claim that this volume is permitted);
- storage only of messages whose sender IDs are listed in the consent manifest;
- local SQLite storage, outside the Git repository;
- a summary containing counts only, never message text.

It does **not** support global search, chat discovery, scraping arbitrary public groups, bulk export, proxy/account rotation, rate-limit bypass, automated replies, or cloud upload. It stops on API errors; it does not attempt to evade platform limits.

## Permission and consent gate

Every source entry must declare:
- access_authorized: true;
- all_relevant_users_consented: true;
- consent_for_ai_processing: true;
- a local reference to the actual consent records;
- the sender IDs covered by those records;
- a bounded max_messages.

The manifest is an operator attestation and a software gate, **not proof** that consent is valid or complete. The actual consent records must be retained privately. Consent must be individual, informed, affirmative, continuing, and specific to the source/content and intended AI processing. If any relevant author has not consented, do not collect that source. Do not send content to an external model or service unless the consent also covers that transfer and processing.

Telegram's current API terms refer to the Content Licensing and AI Scraping terms. The latter prohibit access to user-generated content beyond ordinary, legitimate, intended Telegram use and prohibit scraping/aggregation for AI/ML development, enhancement, benchmarking, or deployment, subject to a narrow exception requiring consent from all relevant users for the specific context. Telegram's Bot Developer Terms separately prohibit using bots to create large datasets, including by scraping public groups/channels. These terms do not define a numerical threshold for "large dataset". See:
- https://core.telegram.org/api/terms
- https://telegram.org/tos/content-licensing
- https://telegram.org/tos/bot-developers

This adapter does not make an otherwise prohibited collection permissible. If the required consent cannot realistically be obtained for a group/channel, use public web pages, official research publications, direct voluntary submissions, or another source whose terms permit the intended use.

## Local setup

Install Python 3.11+ and the optional Telethon library:

    python -m pip install telethon

Create a private manifest on the local machine (example structure; replace every placeholder and use only after obtaining actual consent):

    {
      "schema_version": 1,
      "purpose": "Human-supervised research; content may be analyzed by an AI system.",
      "sources": [
        {
          "source": "@example_source",
          "access_authorized": true,
          "all_relevant_users_consented": true,
          "consent_for_ai_processing": true,
          "consent_record_ref": "private/path/to/consent-records",
          "consented_sender_ids": [123456789],
          "max_messages": 25
        }
      ]
    }

Set TELEGRAM_API_ID and TELEGRAM_API_HASH in the local environment. Obtain them through Telegram's official developer process; never paste them into chat or commit them. Run:

    python -m agent.telegram_collector --manifest /private/path/telegram-consent.json

On first use, Telethon may request the Telegram phone number and login code in the local terminal. The session file and SQLite database default to ~/.local/share/cognitive-continuity-agent/. Both paths are rejected if placed inside this repository. Never upload the session file, manifest, database, or message content to this public repository or its Actions artifacts.

The 250-message cap is a conservative engineering bound only. It is not a legal safe harbour. A small collection can still violate terms or privacy rights if the purpose or permissions are wrong.
