<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## What failed and why

A first candidate appended seven ticket buttons from the current `mc_servers` roster while preserving the eight old buttons. The live panel already contained semantic equivalents for some current servers, including `Linggango`. Independent Sol verification correctly rejected the candidate because `Linggango` appeared twice.

A second correction was attempted on top of that flawed candidate and appended another six buttons, which compounded duplicates. The reliable recovery was to use a fresh rollback dump captured before the correction, rebuild the candidate from that immutable baseline, and then apply one narrow transaction.
