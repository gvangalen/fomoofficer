/** Shared physical layout for the floating navigation and chat entry. */
export const MOBILE_CHROME = { tabHeight: 64, composerHeight: 56, composerGap: 16, contentGap: 16 };
export function mobileChromeLayout(safeBottom: number, keyboardVisible = false) {
  const bottom = Math.max(Number.isFinite(safeBottom) ? safeBottom : 0, 12);
  const composerBottom = bottom + MOBILE_CHROME.tabHeight + MOBILE_CHROME.composerGap;
  return { tabBottom: bottom, tabHeight: MOBILE_CHROME.tabHeight, composerBottom,
    composerHeight: MOBILE_CHROME.composerHeight,
    contentBottom: keyboardVisible ? MOBILE_CHROME.contentGap : composerBottom + MOBILE_CHROME.composerHeight + MOBILE_CHROME.contentGap };
}
