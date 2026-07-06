import queue
import subprocess
import threading
import time


class BashSession:
    MAX_OUTPUT_LINES = 1000

    def __init__(self):
        self.process = subprocess.Popen(
            ["/bin/bash"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        self.output_queue = queue.Queue()
        self.stdout_reader = threading.Thread(
            target=self._read_stdout,
            daemon=True,
        )
        self.stdout_reader.start()

    def _read_stdout(self):
        for line in self.process.stdout:
            self.output_queue.put(line)

    def _truncate_output(self, output):
        if (total_len := len(output)) > self.MAX_OUTPUT_LINES:
            output = output[: self.MAX_OUTPUT_LINES]
            output.append(
                f"(Showing {self.MAX_OUTPUT_LINES} of "
                + f"{total_len} total lines for brevity.)\n"
            )
        return "".join(output)

    def run(self, command, timeout):
        self.process.stdin.write(command + "\n")
        self.process.stdin.write("echo __DONE__\n")

        output = []
        start = time.monotonic()
        while not output or output[-1] != "__DONE__\n":
            already_elapsed = time.monotonic() - start
            remaining = timeout - already_elapsed
            if remaining < 0:
                return True, f"Command timed out after {timeout} seconds."

            try:
                output.append(self.output_queue.get(timeout=timeout - already_elapsed))
            except queue.Empty:
                return True, f"Command timed out after {timeout} seconds."

        return False, self._truncate_output(output[:-1])

    def close(self):
        self.process.stdin.write("exit\n")
        try:
            self.process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait()
