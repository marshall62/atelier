import random
from pathlib import Path

from atelier.library import Pose, ZipEntry
from atelier.session import Session
from atelier.timer import PoseTimer, format_mmss


def entry(name, poses):
    return ZipEntry(path=Path(f"{name}.zip"),
                    poses=[Pose(f"{name}{i:03d}", [f"{name}{i:03d}/{j}.jpg" for j in range(n)])
                           for i, n in enumerate(poses, 1)])


def test_no_repeat_until_exhausted_and_never_same_twice():
    s = Session([entry("A", [3, 3, 3]), entry("B", [3, 3])], random.Random(1))
    seen = [s.skip_pose().key for _ in range(5)]
    assert len(set(seen)) == 5
    prev = s.current.key
    for _ in range(50):  # across deck refills
        assert s.skip_pose().key != prev
        prev = s.current.key


def test_dump_is_pose_wide_and_session_only():
    s = Session([entry("A", [4, 4])], random.Random(2))
    first = s.skip_pose()
    second = s.dump_pose()
    assert second.key != first.key
    for _ in range(30):
        assert s.skip_pose().key != first.key
    assert s.available_poses() == 1
    assert Session([entry("A", [4, 4])]).available_poses() == 2  # fresh session forgets


def test_dumping_everything_ends():
    s = Session([entry("A", [2, 2])], random.Random(3))
    s.skip_pose()
    assert s.dump_pose() is not None
    assert s.dump_pose() is None


def test_single_pose_skip_changes_photo():
    s = Session([entry("A", [5])], random.Random(4))
    s.skip_pose()
    for _ in range(20):
        old = s.current.index
        assert s.skip_pose().index != old


def test_rotate_wraps():
    s = Session([entry("A", [3])], random.Random(5))
    s.skip_pose()
    s.current.index = 0
    assert s.rotate(-1).index == 2
    assert s.rotate(+1).index == 0


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def test_bell_once_at_one_minute():
    c = Clock(); t = PoseTimer(c); t.start(300)
    c.t = 239; assert not t.poll_bell()
    c.t = 241; assert t.poll_bell() and not t.poll_bell()
    c.t = 300; assert t.expired


def test_no_bell_for_one_minute_pose():
    c = Clock(); t = PoseTimer(c); t.start(60)
    c.t = 30; assert not t.poll_bell()


def test_extend_rearms_bell():
    c = Clock(); t = PoseTimer(c); t.start(120)
    c.t = 70; assert t.poll_bell()
    t.extend(300)
    c.t = 200; assert not t.poll_bell()
    c.t = 370; assert t.poll_bell()


def test_format():
    assert format_mmss(300) == "5:00" and format_mmss(59.2) == "1:00" and format_mmss(0) == "0:00"
