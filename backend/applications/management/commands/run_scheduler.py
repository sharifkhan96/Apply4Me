import logging
import signal
import time

from django.core.management.base import BaseCommand

from applications.engine.scheduler import run_due
from travel.watcher import run_due_watches


def run_all():
    return run_due() + run_due_watches()


class Command(BaseCommand):
    help = "Run scheduled applications and travel watches when they're due. Keep it running next to the web server."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process due applications once and exit (for cron).")
        parser.add_argument("--interval", type=int, default=20, help="Seconds between checks (default 20).")

    def handle(self, *args, once=False, interval=20, **options):
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
        if once:
            self.stdout.write(f"Processed {run_all()} scheduled job(s).")
            return
        stop = {"now": False}
        signal.signal(signal.SIGTERM, lambda *_: stop.update(now=True))
        self.stdout.write(self.style.SUCCESS(f"Apply4Me scheduler running, checking every {interval}s. Ctrl+C to stop."))
        try:
            while not stop["now"]:
                count = run_all()
                if count:
                    self.stdout.write(f"Processed {count} scheduled job(s).")
                time.sleep(interval)
        except KeyboardInterrupt:
            pass
