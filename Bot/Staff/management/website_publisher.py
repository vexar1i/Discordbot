import asyncio
import base64
import hashlib
import logging
import os
from urllib.parse import quote

import aiohttp


logger = logging.getLogger(__name__)


class WebsiteStaffPublisher:
    def __init__(self, token, repository, path="website_staff.json", branch=None, retry_delay=60):
        parts = repository.split("/")
        if len(parts) != 2 or not all(parts):
            raise ValueError("GITHUB_STAFF_REPOSITORY must be in owner/repository format.")
        if not path.strip() or any(part in (".", "..") for part in path.split("/")):
            raise ValueError("GITHUB_STAFF_PATH must be a file path in the repository.")
        self.token = token
        self.repository = "/".join(quote(part, safe="") for part in parts)
        self.path = quote(path.lstrip("/"), safe="/")
        self.branch = branch
        self.retry_delay = retry_delay
        self.task = None
        self.pending = False
        self.local_path = None

    @classmethod
    def from_environment(cls):
        token = os.getenv("GITHUB_STAFF_TOKEN", "").strip()
        repository = os.getenv("GITHUB_STAFF_REPOSITORY", "").strip()
        if not token or not repository:
            if token or repository:
                logger.warning("GitHub staff publishing needs both GITHUB_STAFF_TOKEN and GITHUB_STAFF_REPOSITORY.")
            return None
        try:
            return cls(token, repository, os.getenv("GITHUB_STAFF_PATH", "website_staff.json"),
                       os.getenv("GITHUB_STAFF_BRANCH") or None)
        except ValueError as error:
            logger.error("GitHub staff publishing is disabled: %s", error)
            return None

    def notify(self, path):
        self.local_path = path
        self.pending = True
        if self.task is None or self.task.done():
            self.task = asyncio.create_task(self._run())

    async def _run(self):
        while self.pending:
            self.pending = False
            try:
                await self.publish(self.local_path.read_bytes())
            except Exception:
                logger.exception("Could not publish website staff to GitHub; retrying in %s seconds.", self.retry_delay)
                self.pending = True
                await asyncio.sleep(self.retry_delay)

    async def publish(self, content):
        url = f"https://api.github.com/repos/{self.repository}/contents/{self.path}"
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
            async with session.get(url, params={"ref": self.branch} if self.branch else None) as response:
                if response.status == 404:
                    existing_sha = None
                elif response.status == 200:
                    existing_sha = (await response.json())["sha"]
                else:
                    raise RuntimeError(f"GitHub could not read the staff file (HTTP {response.status}).")
            git_sha = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
            if git_sha == existing_sha:
                return
            payload = {"message": "Update website staff", "content": base64.b64encode(content).decode("ascii")}
            if existing_sha is not None:
                payload["sha"] = existing_sha
            if self.branch:
                payload["branch"] = self.branch
            async with session.put(url, json=payload) as response:
                if response.status not in (200, 201):
                    raise RuntimeError(f"GitHub could not update the staff file (HTTP {response.status}).")