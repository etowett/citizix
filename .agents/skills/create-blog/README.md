# create-blog

A project-level Claude Code skill for the citizix.com Hugo blog that turns supplied content — a path to an external file (raw notes, a draft `.md`, or `.txt`) or pasted text — into an SEO-friendly Hugo blog post in `content/post/` with correct front matter, reusing the site's existing categories and tags, and validates it with `make content-sanity`. Example usage: `/create-blog ./draft.md` (or paste your notes and ask to "turn this into a blog post").
