/** Move to another screen, e.g. go("#/matches"). */
export function go(hash) {
  window.location.hash = hash;
}

// Each screen gets a number in the browser's history. A screen that already has
// one was visited before, so we are going back (or forward) to it.
const scrolls = {}; // number -> how far down the page was
let here = 0;

export function startHistory() {
  window.history.scrollRestoration = "manual";
  here = window.history.state?.screen ?? 0;
  window.history.replaceState({ screen: here }, "");
}

/** Call on each move. Returns how far down the new screen should open. */
export function noteMove() {
  scrolls[here] = window.scrollY;
  const seen = window.history.state?.screen;
  if (seen === undefined) {
    here = here + 1;
    delete scrolls[here];
    window.history.replaceState({ screen: here }, "");
    return 0;
  }
  here = seen;
  return scrolls[here] || 0;
}

export const canGoBack = () => here > 0;

/** Lists load after the page opens, so wait until it is long enough (1.5 seconds at most). */
export function scrollToPlace(y) {
  window.scrollTo(0, 0);
  if (!y) return;
  const screen = here;
  const until = Date.now() + 1500;
  const tryNow = () => {
    if (here !== screen) return;
    if (document.documentElement.scrollHeight >= y + window.innerHeight || Date.now() > until) window.scrollTo(0, y);
    else setTimeout(tryNow, 50);
  };
  tryNow();
}
