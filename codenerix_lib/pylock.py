#
# django-codenerix
#
# Codenerix GNU
#
# Project URL : http://www.codenerix.com
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""
Library to handle lockers over files
"""

__version__ = "2023033000"

import fcntl
import os

__all__ = ["pylock", "PyLock", "AlreadyLocked"]


class PyLock:  # noqa: N801
    """
    Function to control locking flags over a file
    """

    def __init__(self, lockfile, locktype, verbose=False):
        """
        Parameters:
        - `lockfile`: name of the file to check/apply the locking.
        - `locktype`: possible values are:
                wait: on a call to lock() function, the system will wait
                        to get the locker
                lock: on a call to lock() function, if locked the system
                        will raise an AlreadyLocked exception
        - `verbose`:  enable verbose mode
        """

        # Save config
        self.__lockfile = lockfile
        self.__locktype = locktype
        self.__fd = None
        self.__verbose = verbose

        # Show header if verbose
        if self.__verbose:  # pragma: no cover
            print(
                f"{self.__verbose} - VERBOSE MODE ENABLED: "
                f'lockfile="{self.__lockfile}" - locktype="{self.__locktype}"',
            )

        # Check file exists and create it if it does not
        if not os.path.exists(lockfile):
            if self.__verbose:  # pragma: no cover
                print(
                    f"{self.__verbose} - Lockfile not found, creating a new one!",
                )
            file = open(lockfile, "w")
            file.close()

        # Check locktype
        if locktype not in ["wait", "lock"]:
            raise TypeError("Locking type unknown")

    def __del__(self):
        """
        when dying make sure the lock become free
        """
        # If file was open, close it and delete it!
        if self.__fd:
            if self.__verbose:  # pragma: no cover
                print(f"{self.__verbose} - Cloing FD")
            self.__fd.close()
            self.__fd = None

    def __open(self) -> int:
        """
        Open the lock file without truncating it: read-write when allowed,
        read-only otherwise. flock() needs no write access on a local
        filesystem, so an account that cannot write a lock file created by
        another one still takes the lock. Read-write stays first because
        flock() over NFS needs a descriptor open for writing.
        """
        try:
            return os.open(self.__lockfile, os.O_RDWR | os.O_CREAT, 0o666)
        except PermissionError:
            return os.open(self.__lockfile, os.O_RDONLY)

    def lock(self):
        """
        Try to get locked the file
        - the function will wait until the file is unlocked if 'wait'
            was defined as locktype
        - the funciton will raise AlreadyLocked exception if 'lock' was
            defined as locktype
        """

        # Open file
        if not self.__fd:
            if self.__verbose:  # pragma: no cover
                print(f"{self.__verbose} - Opening FD")
            self.__fd = os.fdopen(self.__open(), "rb")

        if self.__locktype == "wait":  # pragma: no cover
            # Try to get it locked until ready
            if self.__verbose:
                print(f"{self.__verbose} - Wait lock!")
            fcntl.flock(self.__fd.fileno(), fcntl.LOCK_EX)
        elif self.__locktype == "lock":
            # Try to get the locker if can not raise an exception
            if self.__verbose:  # pragma: no cover
                print(f"{self.__verbose} - Normal lock!")
            try:
                fcntl.flock(self.__fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                if self.__verbose:  # pragma: no cover
                    print(f"{self.__verbose} - Already locked!")
                raise AlreadyLocked("File is already locked") from error

    def free(self):
        """
        Set the locked file free
        """

        if self.__verbose:  # pragma: no cover
            print(f"{self.__verbose} - Free lock! (Closing FD)")

        # Close file
        self.__fd.close()
        self.__fd = None


# Exceptions classes
class AlreadyLocked(Exception):
    def __init__(self, string):
        self.string = string

    def __str__(self):
        return self.string


# Stay compatible with older versions
pylock = PyLock
