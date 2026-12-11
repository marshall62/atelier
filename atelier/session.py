"""Random-mode pose selection (no Qt dependency).

A *pose* is one folder of photos taken from many angles. The session picks poses
at random without repeating until every pose has been shown, never shows a
dumped pose again (dumps last only for this session), and lets you step
through the photos of the current pose to "spin" the model.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List, Optional, Set, Tuple

from .library import Pose, ZipEntry

PoseKey = Tuple[str, str]  # (zip path, pose folder)


def pose_key(entry: ZipEntry, pose: Pose) -> PoseKey:
    return (str(entry.path), pose.name)


@dataclass
class Selection:
    entry: ZipEntry
    pose: Pose
    index: int  # photo index within the pose

    @property
    def key(self) -> PoseKey:
        return pose_key(self.entry, self.pose)

    @property
    def member(self) -> str:
        return self.pose.images[self.index]

    @property
    def count(self) -> int:
        return len(self.pose.images)

    def member_at(self, step: int) -> str:
        return self.pose.images[(self.index + step) % self.count]


class Session:
    def __init__(self, entries: List[ZipEntry], rng: Optional[random.Random] = None):
        self.rng = rng or random.Random()
        self.pool = [(e, p) for e in entries for p in e.poses if p.images]
        self.dumped: Set[PoseKey] = set()
        self.current: Optional[Selection] = None
        self._deck: List[Tuple[ZipEntry, Pose]] = []

    def available_poses(self) -> int:
        return sum(1 for e, p in self.pool if pose_key(e, p) not in self.dumped)

    def _refill(self) -> None:
        deck = [(e, p) for e, p in self.pool if pose_key(e, p) not in self.dumped]
        self.rng.shuffle(deck)
        # deck.pop() takes from the end: don't repeat the pose just shown
        if len(deck) > 1 and self.current and pose_key(*deck[-1]) == self.current.key:
            deck[0], deck[-1] = deck[-1], deck[0]
        self._deck = deck

    def _draw(self) -> Optional[Tuple[ZipEntry, Pose]]:
        while True:
            if not self._deck:
                self._refill()
                if not self._deck:
                    return None
            e, p = self._deck.pop()
            if pose_key(e, p) not in self.dumped:
                return e, p

    def skip_pose(self) -> Optional[Selection]:
        """Move to a different pose (random photo). None if no poses remain."""
        drawn = self._draw()
        if drawn is None:
            self.current = None
            return None
        entry, pose = drawn
        index = self.rng.randrange(len(pose.images))
        cur = self.current
        if cur and cur.key == pose_key(entry, pose) and len(pose.images) > 1:
            while index == cur.index:  # only one pose left: at least change photo
                index = self.rng.randrange(len(pose.images))
        self.current = Selection(entry, pose, index)
        return self.current

    def dump_pose(self) -> Optional[Selection]:
        """Never show the current pose again this session, then pick another."""
        if self.current:
            self.dumped.add(self.current.key)
        return self.skip_pose()

    def rotate(self, step: int) -> Optional[Selection]:
        """Previous (-1) / next (+1) photo in the current pose, wrapping around."""
        if self.current:
            self.current.index = (self.current.index + step) % self.current.count
        return self.current
