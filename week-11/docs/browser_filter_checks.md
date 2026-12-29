# Browser filter walkthrough — pending actual manual evidence

Open `week-09/reports/dashboard_v1.html` in a browser. These are verified
expected values; the rendering check passed in M3, but real interaction has not
been claimed. Change the industry dropdown to each option and compare the
displayed total, high-priority leads, mean score and distribution. Capture
screenshots or record actual observations.

| Filter option | Expected leads | Expected high | Expected mean | Actual / result |
|---|---:|---:|---:|---|
| All industries | 5,000 | 1,111 | 40.8 | |
| Agriculture | 509 | 97 | 38.6 | |
| Construction | 975 | 218 | 41.0 | |
| Healthcare | 510 | 138 | 43.1 | |
| Manufacturing | 1,972 | 428 | 40.9 | |
| Retail | 1,034 | 230 | 40.4 | |

Also verify:

- [ ] Switching back to All industries restores its values.
- [ ] Priority counts and histogram update without a reload.
- [ ] Historical model metrics clearly remain full-cohort evidence.
- [ ] No console errors, clipping or misleading outcome labels.

Tester: ____________________  
Date: ____________________  
Evidence filenames: ____________________  
Actual feedback / issues: ____________________
