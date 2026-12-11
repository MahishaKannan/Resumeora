# Publishing your portfolio website on GitHub Pages (free)

The **Portfolio** page builds a one-page website from your saved details. It is plain HTML and CSS: no build step and no JavaScript.

## 1. Download the website
1. Save your details on **Build Resume**.
2. Open **Portfolio**, pick a theme (Midnight Violet, Ocean, Forest or Clean Light) and the sections to show.
3. Check the preview carefully. The website will be **public**. Your phone number is never added.
4. Click **⬇️ Download website (.zip)** and unzip it. You get a `portfolio` folder with:
   - `index.html`: the page
   - `style.css`: the design
   - `README.md`: these steps
   - `.nojekyll`: tells GitHub Pages to serve the files as they are (hidden on some computers)

## 2. Create the repository
1. Sign in at <https://github.com> and click **New repository**.
2. Name it `portfolio` (address: `https://your-username.github.io/portfolio/`) or `your-username.github.io` (address: `https://your-username.github.io/`).
3. Choose **Public** and click **Create repository**.

## 3. Upload the files
1. Click **Add file → Upload files**.
2. Drag in all four files from the `portfolio` folder (show hidden files to see `.nojekyll`).
3. Click **Commit changes**.

## 4. Turn on Pages
1. Open **Settings → Pages**.
2. Under **Build and deployment**, choose **Deploy from a branch**, branch `main`, folder `/ (root)`, then **Save**.
3. Wait a minute and refresh. The site address appears at the top of the Pages settings.

## Updating later
Change your details in Resumeora, download the website again and upload the new files to the same repository. They replace the old ones.

## Problems
| Problem | Fix |
|---|---|
| 404 page | Wait 1–2 minutes; check that `index.html` is in the root of the repository, not inside a folder |
| Page has no colours | `style.css` was not uploaded, or it is in a sub-folder |
| Private repository | GitHub Pages on free accounts needs a public repository |
