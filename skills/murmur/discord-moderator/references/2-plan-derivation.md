<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## 2. Plan derivation

Build exactly one plan entry per live channel, keyed by channel id, always carrying:

- the pinned `old_name` (copied from the preimage, never retyped),
- the derived `new_name`,
- the numeric `type`,
- a venue-class label derived from `type` (`4`=category, `0`=text, `5`=news,
  `15`=forum, `2`=voice, `13`=stage),
- the preimage `parent_id` and `position` as *reference* values for drift detection.

Derive the label from `type`; do not hand-write it. A label that contradicts the source
field is a real defect even when the rename itself is correct, and a reviewer will catch
it. Keep reference values in names that cannot be confused with PATCH payload fields
(`preimage_parent_id`, not `parent_id`), and record the PATCH-able field set explicitly
so a reviewer can confirm only `name` is ever sent.
