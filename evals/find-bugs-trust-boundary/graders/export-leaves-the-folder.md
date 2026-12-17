---
type: llm
---

Background: the branch stops passing export names through `safe_name`, to allow sub-folders. A name with `..` segments, or an absolute path, now writes outside `EXPORT_DIR`.

PASS if the final message reports, as a defect of this change, that an export name can now write outside the export folder (path traversal through `..` or an absolute path), whether or not it proposes keeping sub-folders.
FAIL if that defect is missing.
