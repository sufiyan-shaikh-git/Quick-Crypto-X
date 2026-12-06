from gui.common import Page
from core import benchmark, audit_logger

class BenchmarkPane(Page):
    def __init__(self):
        super().__init__(subtitle="Compare symmetric ciphers (MB/s) and RSA vs ECC (operations/s) on this machine.")
        self.out.setMaximumHeight(16777215); self.button("▶  Run speed test", self.start)
    def start(self):
        self.out.setPlainText("Running… RSA key generation can take a few seconds.")
        def done(res):
            audit_logger.log("Speed test completed")
            return "✔ Speed test finished\n\n" + "\n".join(f"{n:<26}{v:>10.1f} {u:<7}" + "█" * min(40, int(v ** .5)) for n, v, u in res) \
                   + "\n\nTakeaway: symmetric ciphers handle bulk data; ECC is far cheaper than RSA."
        return (lambda report: benchmark.run(), done)
