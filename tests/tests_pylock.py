import os
import tempfile

import pytest
from pytest import raises

from codenerix_lib.pylock import AlreadyLocked, PyLock


def test_pylock():
    # Get temporal file
    f = tempfile.NamedTemporaryFile(delete=False)
    f.close()

    # Get temporal filename
    filename = tempfile.mktemp()
    assert not os.path.exists(filename)
    locker0 = PyLock(filename, "lock")
    assert os.path.exists(filename)
    locker0.lock()
    del locker0
    os.unlink(filename)
    assert not os.path.exists(filename)

    # Wrong type
    with raises(TypeError) as error:
        locker1 = PyLock(f.name, "abc")
    assert str(error.value) == "Locking type unknown"

    # locker1 = PyLock(f.name, "lock", verbose="1")
    # locker2 = PyLock(f.name, "lock", verbose="2")
    locker1 = PyLock(f.name, "lock")
    locker2 = PyLock(f.name, "lock")

    locker1.lock()
    with raises(AlreadyLocked) as error:
        locker2.lock()
    locker1.free()
    assert str(error.value) == "File is already locked"

    locker2.lock()
    with raises(AlreadyLocked) as error:
        locker1.lock()
    locker2.free()
    assert str(error.value) == "File is already locked"

    # Remove the temporal file
    os.unlink(f.name)


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores the file mode")
def test_pylock_read_only_lockfile(tmp_path):
    # A lock file created by another account and not writable by this one
    filename = tmp_path / "shared.lock"
    filename.write_bytes(b"")
    filename.chmod(0o444)

    locker1 = PyLock(str(filename), "lock")
    locker2 = PyLock(str(filename), "lock")
    locker1.lock()
    with raises(AlreadyLocked):
        locker2.lock()
    locker1.free()
    locker2.lock()
    locker2.free()


def test_pylock_keeps_lockfile_content(tmp_path):
    # Opening the lock file no longer truncates it
    filename = tmp_path / "content.lock"
    filename.write_bytes(b"1234\n")

    locker = PyLock(str(filename), "lock")
    locker.lock()
    locker.free()
    assert filename.read_bytes() == b"1234\n"
