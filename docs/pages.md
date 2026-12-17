# Landing page

Plain HTML and CSS; no dependencies or compilation. Only this directory is uploaded by `.github/workflows/pages.yml`. Project `docs/` stays outside the artifact. Links to documentation open the public GitHub repository.

Preview from the repository root:

```sh
python3 -m http.server 8000 --directory site
```

Open http://localhost:8000. Relative asset paths also work under `/anvil/`.

Before the first deployment, a repository administrator must select **Settings → Pages → Build and deployment → Source → GitHub Actions**. Merge the workflow into `main`; every push to `main` publishes the static site at https://rcmendes.github.io/anvil/. The workflow can also be run manually on `main`.

Check the Actions run, the resulting Pages URL, and a mobile viewport after publishing. A local test does not prove deployment succeeded.

No custom domain is configured. To add one, configure the domain and DNS through GitHub Pages settings; if keeping a CNAME file, put it in `site/`. No newsletter or waitlist collects visitor data. Add a third-party embed only when a provider has been chosen.
