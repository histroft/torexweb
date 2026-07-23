# RENDER_NEW + Torex

The renderer source is based on `adolf13/RENDER_NEW` commit
`213fa294cef38425a8b3131267ba2a18c725b94c`.

`WEB_NST` talks to the renderer through `api_server.py`:

```powershell
.\.venv\Scripts\python.exe api_server.py
```

`torex_fin/WEB_NST` connects to `http://127.0.0.1:5000` by default. Set
`RENDER_HOST=127.0.0.1` for a local-only API or `0.0.0.0` for a separately
protected network deployment.

RENDER_NEW stores furniture sources as `.blend`. Generate the ignored runtime
OBJ/MTL assets after cloning or updating the repository:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe' `
  --background `
  --python scripts\export_furniture_assets.py `
  -- furniture --force
```

Linux uses the same command with its `blender` executable. Runtime settings can
be overridden with the variables documented in `.env.example`.
