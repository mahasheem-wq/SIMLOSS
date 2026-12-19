# SIMLOSS V2 - 30-day baseline
Replace the five corresponding files in the existing SIMLOSS GitHub repository with these files, keeping them at repository root. Render will redeploy automatically if auto-deploy is enabled.

This version runs 7 or 30 days at 15-minute intervals, four feeders and 20 metered customers, using real OpenDSS. It exports a CSV with simulated electrical measurements and includes a browser chart. No AI/theft detection is claimed. The 30-day job runs synchronously and may exceed request limits on some hosting plans. The simulation output is held in memory and disappears on service restart. Use a persistent database and background worker for production.
