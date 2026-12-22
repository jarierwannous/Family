# Sukano Pocket v1.6

Unofficial, non-commercial mobile puzzle interface. Open the hosted index page, then use your browser's Install app or Add to Home Screen option. The app shell and embedded puzzle work offline; other puzzle image caching depends on browser and source availability. Progress is local to the browser. Large touch controls are the default, with compensation for mobile browser viewport scaling and an alternative layout when height is limited. The game can be played directly in a regular browser without fullscreen. 

Includes movable number entry, candidates, highlighting, Clean Up with recursive singles, zoom, undo/redo and automatic completion checking. A completed grid is compared locally to the official answer for that puzzle when available. If an answer has not been published or indexed, use Check again later. You can also confirm the edge clues in Settings for a separate rule check. A Sudoku-only grid is not declared solved. The archive includes verified dates, puzzle identifiers and official difficulty scores. Use the score range and sort controls to browse; dates outside the indexed archive use estimated IDs, so use exact original puzzle links when necessary.

The `Sync Sukano puzzle archive` GitHub Actions workflow runs twice daily (02:17 and 14:17 UTC) and on manual dispatch. It refreshes recent data and gradually indexes older pages. Only public IDs, dates and scores are stored in `puzzles.json`. The app requests the latest JSON from the repository when opened, with a bundled/cached fallback for offline use. The user's puzzle progress remains in local browser storage.

The same job reads publicly linked solution images, validates the extracted rows, columns and boxes, and stores only SHA-256 checks of the puzzle ID and 81 digits in `checks.json`. It checks new releases first and processes older pages in batches. The reference check uses puzzle #5893. No solution images or completed grids are distributed. If the image format changes or recognition is uncertain, the checker skips those images.

Original puzzles: (c) sukano-puzzles.com, https://sukano-puzzles.com/puzzles/lists
Embedded puzzle: https://sukano-puzzles.com/puzzles/draw/5878 — reconstructed from the original printed clues and grid, with clue values unchanged.

The Sukano Pocket adaptation and embedded puzzle in this directory are distributed under Creative Commons Attribution-NonCommercial-ShareAlike 3.0 Unported: https://creativecommons.org/licenses/by-nc-sa/3.0/. This directory's licence is distinct from any licence applying to other repository projects.
