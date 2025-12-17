"""
Resource limits and timeout handling.
"""

import signal
from contextlib import contextmanager
from typing import Optional

# Resource module is Unix-only, import conditionally
try:
    import resource
    HAS_RESOURCE = True
except ImportError:
    HAS_RESOURCE = False
    resource = None


MAX_MEMORY_MB = 512
MAX_CPU_TIME = 300  # 5 minutes


def set_resource_limits(
    memory_mb: int = MAX_MEMORY_MB,
    cpu_time: int = MAX_CPU_TIME
):
    """
    Set system resource limits.
    
    Args:
        memory_mb: Memory limit in megabytes
        cpu_time: CPU time limit in seconds
    """
    if not HAS_RESOURCE:
        # Resource limits not available on Windows
        return
    
    try:
        # Memory limit (in bytes)
        resource.setrlimit(
            resource.RLIMIT_AS,
            (memory_mb * 1024 * 1024, memory_mb * 1024 * 1024)
        )
        
        # CPU time limit (in seconds)
        resource.setrlimit(
            resource.RLIMIT_CPU,
            (cpu_time, cpu_time)
        )
    except (ValueError, OSError, AttributeError):
        # Resource limits may not be available on all systems
        pass


@contextmanager
def timeout_handler(seconds: int):
    """
    Add timeout to operations.
    
    Args:
        seconds: Timeout in seconds
        
    Yields:
        None
        
    Raises:
        TimeoutError: If operation exceeds timeout
    """
    def timeout_signal(signum, frame):
        raise TimeoutError(f"Operation timed out after {seconds} seconds")
    
    # Set signal handler (Unix only)
    try:
        old_handler = signal.signal(signal.SIGALRM, timeout_signal)
        signal.alarm(seconds)
        
        try:
            yield
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old_handler)
    except (AttributeError, OSError):
        # Windows doesn't support SIGALRM, just yield without timeout
        yield

