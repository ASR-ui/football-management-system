# Put FAMS online (Render + Aiven MySQL)

You do not need Python or MySQL on your computer. The page, the server and the database all run online.
You will make three free accounts: GitHub (holds the code), Aiven (the MySQL database) and Render (runs the server).
Plan about 30 minutes the first time.

What I checked before writing this: Aiven offers a free managed MySQL plan (1 GB, 1 CPU) and Render offers a free web
service for Python apps that goes to sleep when idle. I could not confirm how long Aiven keeps an idle free database
before pausing it, so check their pages (links at the end). Sites change their menus, so button names below may differ a little.

## 1. Put the code on GitHub (no tools needed)
1. Sign up at github.com and click **New repository**. Name it `fams`, choose **Private**, click **Create repository**.
2. On the new repository page click **uploading an existing file**.
3. Open your `fams_roles` project folder. Drag everything inside it into the browser: `server.py`, `requirements.txt`,
   `.gitignore`, `DEPLOY.md`, `main.py` and the folders `static`, `database_`, `models`, `services` and `utils`.
   If GitHub will not take a folder, click **Add file > Create new file**, type the path (for example `static/index.html`)
   as the name, and paste the file's contents.
4. Click **Commit changes**.

## 2. Create the MySQL database on Aiven
1. Sign up at aiven.io. Create a new service, choose **MySQL**, and pick the **Free** plan and a region close to you.
2. Wait until the service shows **Running**.
3. On the service's overview page copy the **Service URI**. It looks like
   `mysql://avnadmin:PASSWORD@host.aivencloud.com:12345/defaultdb?ssl-mode=REQUIRED`.
4. On the same page find the **CA certificate** and copy its text (it starts with `-----BEGIN CERTIFICATE-----`).
5. Keep both somewhere private for step 3. Anyone with the Service URI can read your data.

You do not need to create tables. The server creates them on its first request.

## 3. Run the server on Render
1. Sign up at render.com. Click **New > Web Service** and connect your GitHub account and the `fams` repository.
2. Fill in:
   - **Runtime:** Python 3
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `gunicorn server:app --workers 1 --threads 4 --bind 0.0.0.0:$PORT`
   - **Instance type:** Free
3. Under **Environment variables** add these (name on the left, value on the right):

   | Name | Value |
   |---|---|
   | `FAMS_DB_URL` | the Service URI from Aiven |
   | `FAMS_DB_SSL_CA_PEM` | the CA certificate text from Aiven |
   | `FAMS_OWNER_PASSWORD` | a strong password you choose for the owner account (at least 8 characters) |
   | `FAMS_SECRET` | a long random text, for example 40 random letters and digits |
   | `FAMS_SECURE` | `1` |
   | `FAMS_PROXY` | `1` |

4. Click **Create Web Service** and wait for the deploy to finish. Render shows your address, like `https://fams-xxxx.onrender.com`.

## 4. First login
1. Open your Render address. The first load sets up the tables, so it can be slow.
2. Log in as `owner` with the password you put in `FAMS_OWNER_PASSWORD`.
3. Open **Users** and add accounts for your staff. No default staff account is created when `FAMS_OWNER_PASSWORD` is set.
4. Add your data in this order: Program, Coach, Batch, Player, then Attendance and Fees.

`FAMS_OWNER_PASSWORD` is only used the first time, when the users table is empty. After that, change your password with the
**Password** button in the page. Changing the variable later does nothing.

## If something goes wrong
- **The page says "Database error"**: the message after it says why. Check that `FAMS_DB_URL` is copied in full and that
  the Aiven service shows Running. If the message mentions a certificate, re-copy the whole CA certificate, including the
  BEGIN and END lines, into `FAMS_DB_SSL_CA_PEM`.
- **Cannot log in**: you must use the password from `FAMS_OWNER_PASSWORD`. If you set the variable after the first
  visit, the owner already exists with another password. Fix this by emptying the `users` table in Aiven's query tool
  (`delete from users;`) and reloading the page.
- **The first load takes a long time**: free Render services sleep when idle and need time to wake up.
- **Deploy fails on the build step**: open the Render log and send me the last lines.
- **Lost the app after a break**: Aiven may pause or remove idle free databases. Export your data now and then
  (Aiven keeps backups, and its query tool can export tables).

## Staying safe on the public internet
- Use a strong owner password and give each staff member their own account.
- Anyone who knows your address can see the login page, so do not share the Service URI or `FAMS_SECRET`.
- Passwords are stored as plain SHA-256 hashes, the same as your console app, so they stay compatible. A leaked database
  would make weak passwords easy to guess. Ask me if you want stronger hashing, which would stop the console version from
  logging in to those accounts.

Sources checked: [Aiven free MySQL](https://aiven.io/free-mysql-database), [Aiven free tier docs](https://github.com/aiven/aiven-docs/blob/main/docs/products/mysql/concepts/mysql-free-tier.md),
[Render free hosting review, 2026](https://dev.to/build996/render-free-hosting-review-2026-deploy-web-apps-databases-and-cron-jobs-for-free-b39).
