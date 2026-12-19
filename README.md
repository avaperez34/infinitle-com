# infinitle-com

Infinitle.com — hub of the Infinitle network of trusted Gulf guides (GitHub Pages).

## Infinitle Agent (Static Network Search)

Infinitle Agent searches all 13 live Infinitle network sites plus `infinitle.com` client-side with zero external API keys or AI service costs.

- **Client engine:** `assets/js/agent-search.js` (prefix + fuzzy matching, EN + AR orthographic normalization, site filter chips, group-by-site toggle, lazy per-site shard loading).
- **Index files:** `assets/search/en/index.json`, `assets/search/ar/index.json`, `assets/search/meta.json`, and per-site shards under `assets/search/{en,ar}/sites/<site>.json`.

### Rebuilding the search index

Requires only Python 3 standard library:

```bash
# Rebuild directly from the live sitemaps & data JSONs:
python3 tools/build_search_index.py

# Or rebuild from local clones of avaperez34/<repo> in ../sites:
python3 tools/build_search_index.py --source repos --repos-dir ../sites
```

After rebuilding, commit and push the updated files under `assets/search/`.
