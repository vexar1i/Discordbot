import asyncio
import base64
import json
import logging
import re
from pathlib import Path
from urllib.parse import quote

import aiohttp

from Bot import config

logger = logging.getLogger(__name__)
PUBLIC_FIELDS = {"name", "picture", "role", "veteran"}


class WebsiteStaffPublisher:
    def __init__(self, path: Path, token: str):
        self.path = path
        self.token = token
        self.branch = config.WEBSITE_GITHUB_BRANCH
        self.url = (
            f"https://api.github.com/repos/{config.WEBSITE_GITHUB_REPOSITORY}/contents/"
            f"{quote(config.WEBSITE_GITHUB_PATH, safe='/')}"
        )
        self._published_content = None

    async def publish_once(self, session: aiohttp.ClientSession):
        text = await asyncio.to_thread(self.path.read_text, encoding="utf-8")
        entries = json.loads(text)
        if not isinstance(entries, dict) or any(
            not re.fullmatch(r"[0-9a-f]{32}", public_id)
            or not isinstance(entry, dict)
            or set(entry) != PUBLIC_FIELDS
            or any(not isinstance(value, str) for value in entry.values())
            or entry["veteran"] not in {"true", "false"}
            for public_id, entry in entries.items()
        ):
            raise ValueError("Refusing to publish invalid public staff data; private records must never be uploaded.")
        content = json.dumps(entries, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
        if content == self._published_content:
            return

        sha = None
        async with session.get(self.url, params={"ref": self.branch}, allow_redirects=False) as response:
            if response.status != 404:
                response.raise_for_status()
                remote = await response.json()
                if (response.status != 200 or not isinstance(remote, dict)
                        or remote.get("encoding") != "base64"
                        or not isinstance(remote.get("sha"), str) or not remote["sha"]
                        or not isinstance(remote.get("content"), str)):
                    raise ValueError("GitHub did not return the expected staff file metadata.")
                if json.loads(base64.b64decode(remote["content"])) == entries:
                    self._published_content = content
                    return
                sha = remote["sha"]

        payload = {
            "message": "Update public staff roster\n\n"
                       "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
            "branch": self.branch,
            "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        }
        if sha is not None:
            payload["sha"] = sha
        async with session.put(self.url, json=payload, allow_redirects=False) as response:
            response.raise_for_status()
            if response.status not in {200, 201}:
                raise ValueError("GitHub did not confirm the staff file update.")
            await response.read()
        self._published_content = content
        logger.info("Published the public staff roster to GitHub branch %s", self.branch)

    async def run(self):
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "FurryServices-Discordbot",
        }
        async with aiohttp.ClientSession(headers=headers, timeout=aiohttp.ClientTimeout(total=20)) as session:
            while True:
                try:
                    await self.publish_once(session)
                except (aiohttp.ClientError, TimeoutError, OSError, ValueError):
                    logger.exception("Could not publish the public staff roster to GitHub; retrying in 30 seconds")
                await asyncio.sleep(30)
