"""Transport pacing after x09 throttling. No added requests, no changes to protocol, tickets or scoring."""
import time
from quantevo.p05x import runner


class Paced(runner.Remote):
    def __init__(self,*args):
        super().__init__(*args)
        self.after = 0.

    def chat(self,**kw):
        delay = self.after-time.monotonic()
        if delay>0:
            time.sleep(delay)
        response = super().chat(**kw)
        cooldown = 8
        if response.get("status")=="http_429":
            cooldown = 240 if kw["attempt_index"]==1 else 900
            print("429, backoff",cooldown,flush=True)
        self.after = time.monotonic()+cooldown
        return response


if __name__=="__main__":
    runner.Remote = Paced
    study = runner.run_live("study")
    print(study["ledger"]["total_charged_cny"])
