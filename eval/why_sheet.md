# Grading

After each colon write yes, partly or no.

- correct: does it agree with the reference? Where the repository cannot
  answer, yes means it said so and did not invent a reason.
- supported: do the linked sources show what the answer claims? Write no
  if it claims something and cites nothing.

## 1. Why does the input parser treat a mouse report with no button held as a move rather than a button press?

Reference: Some moves were reported as button presses, and since a press moves focus, inputs lost focus when the mouse merely left them. (https://github.com/Textualize/textual/pull/3647)

### A

~~~~text
The input parser treats mouse reports with no button held (button value 0) as moves rather than presses because, in SGR mode, the encoded button value isn't always incremented by 32 for movement events [pr:3647]. Specifically, a button value of 0 indicates that no mouse button is pressed, whereas a value of 1 indicates a left click [pr:3647]. This distinction prevents false focus loss when the mouse moves without clicking; if such reports were treated as presses, they would incorrectly trigger `ButtonDown` events and cause input fields to lose focus [pr:3647]. The fix involves detecting these movement-only events by checking if the "pressed button" is 0 [pr:3647].
~~~~

- pr:3647: <https://github.com/Textualize/textual/pull/3647>

1A correct: yes
1A supported: yes
note: Gives the lost-focus reason; the pull request says all of it.

### B

~~~~text
The input parser treats a mouse report with no button held as a move rather than a button press because the driver logic in `driver.py` [code:src/textual/driver.py:77-132] explicitly checks for held buttons before generating release events.

When processing a `MouseUp` event, the code only generates a `MouseUp` with a specific button if `message.button` exists and is present in `self._down_buttons`. If no button is held (`not message.button`), this condition fails, preventing a button press event from being sent.

Instead, the code enters the `elif isinstance(message, events.MouseMove):` block. Here, if there are currently held buttons (`self._down_buttons`) and the current message has no button, the driver sends a series of `MouseUp` events for each held button to clear them. It then sets `self._last_move_event = message`, effectively treating the incoming report as a move event while ensuring all previously held buttons are released first. This logic ensures that moving the mouse without holding any buttons does not trigger spurious button press events, but instead properly releases existing buttons and records the movement.
~~~~

- code:src/textual/driver.py:77-132: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/driver.py#L77-L132>

1B correct: no
1B supported: no
note: About driver.py, not the parser, and never mentions focus. The code sends the event regardless, so "prevents a press being sent" is wrong.

## 2. Why does line_trim check whether the trimmed segment has any text left before keeping it?

Reference: An empty segment was being discarded in place of a real cell, which broke CSS outlines. (https://github.com/Textualize/textual/pull/3656)

### A

~~~~text
The `line_trim` function checks if a trimmed segment has text to prevent discarding empty segments that were originally part of the line. When trimming from the start, if the first segment becomes empty after splitting cells, it is removed entirely (`segments.pop(0)`). Similarly, when trimming from the end, if the last segment becomes empty, it is also removed (`segments.pop()`). This logic ensures that lines do not lose structural integrity by removing segments that contribute no visible content. The implementation explicitly handles this in `src/textual/_segment_tools.py` [code:src/textual/_segment_tools.py:136-161]. A pull request addressed a related issue where `line_trim` incorrectly discarded empty cells during CSS outline application, confirming the importance of this check [pr:3656].
~~~~

- code:src/textual/_segment_tools.py:136-161: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_segment_tools.py#L136-L161>
- pr:3656: <https://github.com/Textualize/textual/pull/3656>

2A correct: partly
2A supported: partly
note: Mentions the outline problem but muddles why: it does not say a real cell was lost in place of an empty one.

### B

~~~~text
The `line_trim` function checks whether the trimmed segment has text left to avoid retaining empty Segment objects in the list. This ensures the returned list remains clean and avoids unnecessary memory overhead from zero-length segments [code:src/textual/_segment_tools.py:136-161].

Specifically, when trimming from the start or end:
- If the resulting segment's text is non-empty (`if first_segment.text:`), it replaces the original segment with the trimmed version.
- If the resulting text is empty, the function removes the segment entirely using `segments.pop(0)` or `segments.pop()` [code:src/textual/_segment_tools.py:136-161].

This logic prevents the creation of redundant empty segments that would clutter the data structure without contributing to rendering. The function is part of the text rendering pipeline used in widgets like TextArea, where maintaining clean segment lists aids in accurate layout calculations [code:tests/test_segment_tools.py:67-91].
~~~~

- code:src/textual/_segment_tools.py:136-161: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_segment_tools.py#L136-L161>
- code:tests/test_segment_tools.py:67-91: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/tests/test_segment_tools.py#L67-L91>

2B correct: no
2B supported: no
note: Memory overhead is invented; nothing linked says it.

## 3. Why does a full reflow arrange widgets that are not visible, not only the visible ones?

Reference: Hidden-from-view widgets were missing from the full map, which broke scroll_to_center. (https://github.com/Textualize/textual/pull/2684)

### A

~~~~text
A full reflow arranges all widgets to maintain correct layout geometry and layer ordering for both visible and hidden elements. While `reflow_visible` is optimized for scrolling by only updating exposed widgets, the general `reflow` method (lines 365-429) iterates through the entire widget tree to ensure that hidden widgets retain their intended positions relative to visible ones [code:src/textual/_compositor.py:525-624]. This is critical because visibility changes can affect the layout of children; for instance, a parent's `visibility: hidden` setting only affects itself without hiding its children unless explicitly handled [pr:1327]. Furthermore, ensuring all widgets are accounted for prevents issues where invisible widgets might still interfere with scroll calculations or layer stacking if their geometry is not properly managed during the layout pass [code:src/textual/_compositor.py:615-714].
~~~~

- code:src/textual/_compositor.py:525-624: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_compositor.py#L525-L624>
- pr:1327: <https://github.com/Textualize/textual/pull/1327>
- code:src/textual/_compositor.py:615-714: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_compositor.py#L615-L714>

3A correct: no
3A supported: no
note: Never mentions scroll_to_center breaking. The cited pull request 1327 is about visibility, a different thing.

### B

~~~~text
A full reflow arranges all widgets because the layout order and geometry of visible widgets often depend on hidden siblings. For instance, a docked widget's position is calculated based on the entire sibling list, not just visible ones [code:src/textual/_compositor.py:365-429].

The `reflow` method explicitly calls `_arrange_root(parent, size, visible_only=False)` to ensure every widget is placed correctly before visibility changes are applied [code:src/textual/_compositor.py:365-429]. This prevents layout inconsistencies when a hidden widget becomes visible later. The `visible_only=True` fast-path is only used for scrolling scenarios where the layout structure remains unchanged [code:src/textual/_compositor.py:431-477].
~~~~

- code:src/textual/_compositor.py:365-429: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_compositor.py#L365-L429>
- code:src/textual/_compositor.py:431-477: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_compositor.py#L431-L477>

3B correct: no
3B supported: no
note: Claims docked positions depend on hidden siblings; the links do not show that.

## 4. Why does App.children leave out system modal screens?

Reference: Queries made against the app while the command palette was open gave unexpected results or crashed, so the app returns the screen underneath. (https://github.com/Textualize/textual/pull/3641)

### A

~~~~text
`App.children` excludes `SystemModalScreen` instances to ensure it returns only the currently active screen, which is typically a user-facing interface rather than an internal system component. This design choice isolates the public view from low-level system modals used for functionality like notifications or focus management.

The implementation explicitly filters out these screens using a `try-except` block that iterates through the reversed `_screen_stack`, stopping at the first screen that is not an instance of `SystemModalScreen`. If no such screen exists, it returns an empty tuple [code:src/textual/app.py:992-1012].

This behavior is documented in the code comments for `App.children`, which state: "In the case of the App, it will only ever contain a single child, which will be the currently active screen" and notes that `SystemModalScreen` is set to *not* inherit CSS [code:src/textual/screen.py:2185-2194].

The exclusion ensures that when users access `app.children`, they get the primary interactive screen without interference from system-level modals. This was part of a broader effort to improve command palette query isolation and prevent crashes caused by background processes querying the app while system modals were active [pr:3641].
~~~~

- code:src/textual/app.py:992-1012: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/app.py#L992-L1012>
- code:src/textual/screen.py:2185-2194: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/screen.py#L2185-L2194>
- pr:3641: <https://github.com/Textualize/textual/pull/3641>

4A correct: yes
4A supported: partly
note: Ends on the command palette queries and crashes. The notifications and focus management claim is unsupported.

### B

~~~~text
`App.children` excludes `SystemModalScreen` instances to isolate system-level screens from the main application's view hierarchy [pr:4667]. 

The exclusion is implemented in `src/textual/app.py`'s `children` property, which searches through the screen stack and skips any screen that is an instance of `SystemModalScreen` [code:src/textual/app.py:992-1012].

This design choice ensures that system modals (which are isolated from CSS inheritance) don't interfere with the main application's active screen, maintaining a clean separation between user-facing screens and internal system screens.
~~~~

- pr:4667: <https://github.com/Textualize/textual/pull/4667>
- code:src/textual/app.py:992-1012: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/app.py#L992-L1012>

4B correct: no
4B supported: no
note: Only restates the behaviour. Pull request 4667 is about rebuilding OptionList.

## 5. Why does the compositor skip widgets that have not been mounted?

Reference: So that a widget is only rendered after it has been mounted. (https://github.com/Textualize/textual/pull/3718)

### A

~~~~text
The compositor skips widgets that have not been mounted to avoid rendering or tracking elements that do not exist on the screen yet. This optimization is implemented in the `_arrange_root` method of the compositor [code:src/textual/_compositor.py:525-600].

Specifically, within the `add_widget` helper function (lines 590–610), the code checks if a widget is mounted before adding it to the compositor's internal maps. If `not widget._is_mounted`, the function returns early without processing the widget or its children [code:src/textual/_compositor.py:525-600].

This ensures that only widgets currently attached to the application tree are included in the layout calculations and rendering pipeline, saving resources on unmounted components.
~~~~

- code:src/textual/_compositor.py:525-600: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_compositor.py#L525-L600>

5A correct: partly
5A supported: partly
note: Skips unmounted widgets, but "saving resources" is invented. The check is in the cited lines; its "lines 590-610" is wrong.

### B

~~~~text
The compositor skips non-mounted widgets to ensure they are only rendered after being fully initialized. This prevents rendering incomplete or uninitialized components, which could lead to visual glitches or incorrect layout calculations.

This behavior is explicitly documented in a pull request that merged the change: "Compositor ignores non-mounted widgets" [pr:3718]. The rationale provided is that by ignoring unmounted widgets, Textual guarantees that rendering only occurs after the widget's internal state is ready. An exception exists for scrollbars and corners, which are created dynamically via `Widget` properties rather than being part of the DOM tree [pr:3718].

Additionally, this logic is reflected in test cases where developers verify that static widgets remain visible even during scrolling, ensuring the compositor correctly manages visibility based on mount status [code:tests/test_compositor.py:6-42]. The compositor's internal structure includes a `visible_widgets` set which tracks only those widgets deemed visible and properly mounted [code:src/textual/_compositor.py:285-312].
~~~~

- pr:3718: <https://github.com/Textualize/textual/pull/3718>
- code:tests/test_compositor.py:6-42: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/tests/test_compositor.py#L6-L42>
- code:src/textual/_compositor.py:285-312: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_compositor.py#L285-L312>

5B correct: yes
5B supported: partly
note: Gives the reason. The test it cites is about scrolling, not mounting.

## 6. Why does Select take focus back immediately when its dropdown is dismissed, without waiting for a refresh?

Reference: The delayed refocus happened after the Changed handler had focused something else, so focusing from the handler seemed not to work. (https://github.com/Textualize/textual/pull/5420)

### A

~~~~text
The `Select` widget takes focus back immediately because the `_select_overlay_dismiss` handler explicitly calls `self.focus()` before setting `expanded = False`, ensuring immediate re-focus rather than deferring it. This behavior was intentionally changed to fix a regression where delayed refocusing caused focus to appear lost after the `Changed` message processed [pr:5420]. Previously, `call_after_refresh` calls were used to delay this action, but they were removed as workarounds for issues with updating the `OptionList` that have since been resolved [pr:5420]. The current implementation ensures that if the overlay didn't lose focus, the select re-focuses right away [code:src/textual/widgets/_select.py:658-665].
~~~~

- pr:5420: <https://github.com/Textualize/textual/pull/5420>
- code:src/textual/widgets/_select.py:658-665: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/widgets/_select.py#L658-L665>

6A correct: yes
6A supported: partly
note: Right reason. Says focus() runs before expanded = False; the code does the opposite.

### B

~~~~text
Select takes focus back immediately because the `Dismiss` event handler explicitly calls `self.focus()` when the overlay did not lose focus. This logic is found in the `_select_overlay_dismiss` method [code:src/textual/widgets/_select.py:658-665]. The code checks `if not event.lost_focus:` and then triggers `self.focus()`, which sets focus without waiting for a refresh cycle.
~~~~

- code:src/textual/widgets/_select.py:658-665: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/widgets/_select.py#L658-L665>

6B correct: no
6B supported: yes
note: Describes the code correctly but gives no reason.

## 7. Why must the values of a Select be hashable?

Reference: The legal values are kept in a set, and the bound lets type checkers reject dicts or lists. (https://github.com/Textualize/textual/pull/6034)

### A

~~~~text
The values of a `Select` must be hashable because the widget internally uses a set for `_legal_values` to track valid options [pr:6034]. This design choice ensures that type checkers correctly flag non-hashable types like dictionaries or lists when passed as options.

In the code, `SelectType` is defined with a bound of `Hashable` [code:src/textual/widgets/_select.py:276-279], and the `_legal_values` set is used to validate selections [code:tests/option_list/test_option_list_create.py:66-72].
~~~~

- pr:6034: <https://github.com/Textualize/textual/pull/6034>
- code:src/textual/widgets/_select.py:276-279: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/widgets/_select.py#L276-L279>
- code:tests/option_list/test_option_list_create.py:66-72: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/tests/option_list/test_option_list_create.py#L66-L72>

7A correct: yes
7A supported: partly
note: Right. The option list test it cites has nothing to do with _legal_values.

### B

~~~~text
The values of a `Select` widget must be hashable because the internal implementation uses a set to track legal values, and sets in Python only accept hashable items. This constraint ensures that type checkers correctly flag attempts to pass unhashable types like dictionaries or lists as options [pr:6034].

The code explicitly defines `SelectType` using `TypeVar` with the bound `Hashable`, enforcing this requirement at the type level [code:src/textual/widgets/_select.py:276-279]. The internal use of a set for `_legal_values` is the technical reason behind this restriction, preventing unhashable types from being stored or looked up efficiently [pr:6034].
~~~~

- pr:6034: <https://github.com/Textualize/textual/pull/6034>
- code:src/textual/widgets/_select.py:276-279: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/widgets/_select.py#L276-L279>

7B correct: yes
7B supported: yes
note: Right, and the links show it.

## 8. Why does the app have a batch_update context manager?

Reference: To defer repaint and layout during several changes, which does less work and reduces flicker. (https://github.com/Textualize/textual/pull/1832)

### A

~~~~text
The `batch_update` context manager exists to defer repaints and layout updates, reducing work by combining multiple operations into one and minimizing visual flicker [pr:1832]. It increments a `_batch_count` when entered and decrements it upon exit; if the count reaches zero, the app triggers an idle check to resume rendering [code:src/textual/app.py:1073-1078]. This mechanism was added to improve startup times for applications with many widgets by batching updates rather than flushing them immediately [pr:1832]. A nested batch call increments the count further, ensuring repaints only occur when all batches are closed [code:tests/test_app.py:15-28]. Additionally, a related `Widget.batch` async context manager combines widget locking with app update batching to fix race conditions and improve performance in asynchronous operations [pr:4183] [code:src/textual/widget.py:4414-4430].
~~~~

- pr:1832: <https://github.com/Textualize/textual/pull/1832>
- code:src/textual/app.py:1073-1078: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/app.py#L1073-L1078>
- code:tests/test_app.py:15-28: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/tests/test_app.py#L15-L28>
- pr:4183: <https://github.com/Textualize/textual/pull/4183>
- code:src/textual/widget.py:4414-4430: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/widget.py#L4414-L4430>

8A correct: yes
8A supported: partly
note: Right. "Fix race conditions and improve performance" goes beyond pull request 4183.

### B

~~~~text
The `batch_update` context manager suspends all repaints until the end of the batch [pr:1832]. It was added to reduce startup time for apps with many widgets by deferring layout and rendering work [pr:1832]. The design has two benefits: it performs less work by batching multiple operations together, and it reduces flicker because the screen doesn't update until the batch ends [pr:1832].
~~~~

- pr:1832: <https://github.com/Textualize/textual/pull/1832>

8B correct: yes
8B supported: yes
note: Right, and the pull request says it.

## 9. Why is terminal output written from a separate thread?

Reference: Writing to stdout was slow, sometimes around 20ms, and a thread lets the next frame be prepared meanwhile. (https://github.com/Textualize/textual/pull/1104)

### A

~~~~text
Terminal output is written from a separate thread to avoid blocking the main event loop. Writing to stdout can be slow (up to 20ms per write) because it includes time spent updating the terminal display [pr:1104]. By using a dedicated writer thread, writes become non-blocking and allow the application to work on the next frame simultaneously.

The `WriterThread` class in `_writer_thread.py` runs in the background, queuing text for writing to stdout [code:src/textual/drivers/_writer_thread.py:1-68]. This separation ensures that terminal I/O operations don't interfere with the main application loop's responsiveness.
~~~~

- pr:1104: <https://github.com/Textualize/textual/pull/1104>
- code:src/textual/drivers/_writer_thread.py:1-68: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/drivers/_writer_thread.py#L1-L68>

9A correct: yes
9A supported: yes
note: Matches the pull request and the code.

### B

~~~~text
Terminal output is written from a separate thread to avoid blocking the main application loop. Writing directly to stdout can be surprisingly slow, taking up to 20ms because it includes the time the terminal takes to update the display [pr:1104]. By performing writes in a background thread, these operations become non-blocking, allowing the app to work on the next frame simultaneously [pr:1104]. This separation was further refined by moving the writer thread logic into drivers and ensuring proper flushing and synchronization during shutdown to prevent race conditions [pr:2864], though the core motivation remains performance optimization through concurrency [pr:1104].
~~~~

- pr:1104: <https://github.com/Textualize/textual/pull/1104>
- pr:2864: <https://github.com/Textualize/textual/pull/2864>

9B correct: yes
9B supported: partly
note: Right reason. Pull request 2864 is a Windows shutdown fix, not moving the thread into drivers.

## 10. Why does Content cache the result of splitting itself into lines?

Reference: Splitting content with many styled spans is costly and made selection slow in large highlighted text. (https://github.com/Textualize/textual/pull/5971)

### A

~~~~text
Content caches the result of splitting itself into lines to optimize performance when handling large amounts of marked-up text, as splitting is a non-trivial operation that can become slow with many spans [pr:5971]. By using an `FIFOCache` to store previous split results based on the separator and options, Textual avoids redundant computations during rendering or selection operations [code:src/textual/content.py:1551-1599]. This caching mechanism ensures that if the same content is split again with identical parameters, the cached list of `Content` objects is returned immediately instead of re-processing the text [code:src/textual/content.py:1452-1507].
~~~~

- pr:5971: <https://github.com/Textualize/textual/pull/5971>
- code:src/textual/content.py:1551-1599: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/content.py#L1551-L1599>
- code:src/textual/content.py:1452-1507: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/content.py#L1452-L1507>

10A correct: yes
10A supported: partly
note: Right. One cited range is _divide_spans, a different cache.

### B

~~~~text
Content caches the result of splitting itself into lines to optimize performance, especially when dealing with rich text containing many marked-up spans [pr:5971].

The `split()` method in `Content` can be a non-trivial operation when there are numerous styled spans embedded in the text. Without caching, each call would reprocess all the markup and split operations. The cache stores results keyed by parameters like separator, include_separator, and allow_blank, allowing repeated calls with the same parameters to return cached results instead of recomputing [code:src/textual/content.py:1551-1620].

This optimization was particularly noticeable with very large highlighted code blocks, where selection operations would be slow due to time spent in split.
~~~~

- pr:5971: <https://github.com/Textualize/textual/pull/5971>
- code:src/textual/content.py:1551-1620: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/content.py#L1551-L1620>

10B correct: yes
10B supported: yes
note: Matches the pull request and the split cache.

## 11. Why is there a short delay before the tab underline animates?

Reference: It hides the pause while a tab pane with many widgets mounts, which made the underline jump halfway. (https://github.com/Textualize/textual/pull/3876)

### A

~~~~text
The short delay before the tab underline animates was added to mask a pause that occurs when `tabbed_content` mounts a tab pane with many widgets [pr:3876]. 

In `_highlight_active()` at line 665-670, when animation is enabled and not set to "none", a timer of 0.02 seconds is set before calling `move_underline()`. This delay ensures the animation starts smoothly from the beginning rather than jumping halfway then animating [pr:3876].
~~~~

- pr:3876: <https://github.com/Textualize/textual/pull/3876>

11A correct: yes
11A supported: partly
note: Right. Quotes line numbers and a 0.02 timer but links no code.

### B

~~~~text
The short delay before the tab underline animates was introduced to mask the pause caused when `TabbedContent` mounts a tab pane containing many widgets. This change ensures the animation starts smoothly rather than jumping halfway and then animating [pr:3876]. Additionally, previous work on double-up scrolling of the active tab resulted in animations being kicked off twice, which made them appear to not animate at all; this PR fixed that issue by ensuring the animation is triggered only once [pr:4178].
~~~~

- pr:3876: <https://github.com/Textualize/textual/pull/3876>
- pr:4178: <https://github.com/Textualize/textual/pull/4178>

11B correct: yes
11B supported: partly
note: Right reason. Wrongly says this pull request also fixed the double scroll; that was 4178.

## 12. Why must a widget type selector in TCSS start with an uppercase letter or underscore?

Reference: In nested TCSS it tells selector:pseudo-class apart from declaration:value, since declarations start lowercase. (https://github.com/Textualize/textual/pull/4252)

### A

~~~~text
Widget class names in Textual must start with an uppercase letter or underscore because they are used as CSS type selectors, which follow standard CSS naming conventions for types. The `query_one` method accepts either a TCSS selector string (e.g., `"#mywidget"`) or a widget type [code:src/textual/getters.py:116-131]. When a type is passed, its name becomes the selector.

The restriction exists to ensure compatibility with CSS selectors. Widget classes generate their own selectors based on their class names, and these must match valid CSS type syntax (e.g., `Label`, `MyWidget`). Using lowercase or other invalid characters would break the selector matching logic, as the system expects standard CSS identifiers for types.
~~~~

- code:src/textual/getters.py:116-131: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/getters.py#L116-L131>

12A correct: no
12A supported: no
note: Misses nested TCSS and pseudo-classes; the reason given is invented.

### B

~~~~text
A widget type selector in TCSS must start with an uppercase letter or underscore to disambiguate it from declarations, which always start with a lowercase letter. This rule was established to prevent confusion between selectors and rule-value pairs within nested TCSS syntax. When a user creates a widget subclass that violates this convention (e.g., starting with a lowercase letter), the framework issues a 'SyntaxWarning' to alert them, though they can suppress it if necessary. This design choice ensures the parser can correctly distinguish between structural selectors and attribute declarations during parsing [code:src/textual/css/model.py:110-126].
~~~~

- code:src/textual/css/model.py:110-126: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/css/model.py#L110-L126>

12B correct: yes
12B supported: no
note: Right reason, but the linked lines are a Selector dataclass that shows none of it.

## 13. Why can a container trap focus?

Reference: To keep tabbing inside it, for example a dialog that is not a modal screen. (https://github.com/Textualize/textual/pull/6202)

### A

~~~~text
A container can trap focus to limit tab-to-focus navigation to its children once focus is inside it. This is useful for widgets that act like modal dialogs, where you want to restrict the user to controls within the dialog.

The `trap_focus()` method sets a flag on the container that limits focus traversal when moving forward (tab key). When focus reaches this container and `_trap_focus` is True, subsequent tab presses will only move between children of that container instead of continuing to parent containers or siblings [code:src/textual/dom.py:482-494].
~~~~

- code:src/textual/dom.py:482-494: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/dom.py#L482-L494>

13A correct: yes
13A supported: yes
note: Matches the docstring it cites.

### B

~~~~text
A container can trap focus to restrict tab-to-focus navigation to its children, which is useful for widgets acting like modal dialogs where users should remain confined to controls within the dialog [code:src/textual/dom.py:482-494]. This functionality was added in PR #6202, which merged the ability to "trap" focus on a given container [pr:6202]. The implementation sets an internal flag (`_trap_focus`) when `trap_focus()` is called, limiting the focus chain to descendants once focus enters that container [code:tests/test_focus.py:512-550].
~~~~

- code:src/textual/dom.py:482-494: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/dom.py#L482-L494>
- pr:6202: <https://github.com/Textualize/textual/pull/6202>
- code:tests/test_focus.py:512-550: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/tests/test_focus.py#L512-L550>

13B correct: yes
13B supported: yes
note: Code, pull request and test all show it.

## 14. Why are some terminal escape sequences dropped silently instead of being reported as an ignore key?

Reference: Mapping them to an ignore key still raised a key event that could be bound; they are now only logged. (https://github.com/Textualize/textual/pull/3800)

### A

~~~~text
Some terminal escape sequences are dropped silently rather than reported as "ignore" keys because the code explicitly maps certain sequences to `IGNORE_SEQUENCE` in the `ANSI_SEQUENCES_KEYS` dictionary [code:src/textual/_ansi_sequences.py:14-113]. When a sequence matches an entry in this mapping, it is processed and discarded without generating any key event. The documentation comment for this section states: "The ignore section. Only add sequences here if they are going to be ignored" [code:src/textual/_ansi_sequences.py:374-437]. This design choice prevents the terminal from reporting these specific control codes as keys, effectively treating them as non-key input that should be consumed by the application logic or terminal emulation state rather than reported to the user.
~~~~

- code:src/textual/_ansi_sequences.py:14-113: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_ansi_sequences.py#L14-L113>
- code:src/textual/_ansi_sequences.py:374-437: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_ansi_sequences.py#L374-L437>

14A correct: no
14A supported: partly
note: Never says the ignore key was still a bindable event. The code quote is real.

### B

~~~~text
Some terminal escape sequences are dropped silently because they don't map to any known key or function in Textual's keyboard protocol. The code maps escape sequences to either specific keys (like `Keys.Enter`) or uses `IGNORE_SEQUENCE` for sequences that should be silently ignored [pr:3800].

The `_xterm_parser.py` file has a threshold of 32 characters (`_MAX_SEQUENCE_SEARCH_THRESHOLD = 32`) [code:src/textual/_xterm_parser.py:1-59]. When a sequence exceeds this length, it's treated as invalid and each character is issued as a key press instead.

The `IGNORE_SEQUENCE` constant is defined in `_ansi_sequences.py` [code:src/textual/_ansi_sequences.py:14-113], and sequences mapped to it are silently dropped without raising any key event. This includes terminal-specific sequences like those from Kitty on macOS that use modifier keys differently than other terminals [code:src/textual/_ansi_sequences.py:374-437].

The PR #3800 improved this by making the ignoring of unsupported sequences silent while still logging them to `keys.log` if the key sequence parser logging is enabled, rather than raising a bindable `<ignore>` key event [pr:3800].
~~~~

- pr:3800: <https://github.com/Textualize/textual/pull/3800>
- code:src/textual/_xterm_parser.py:1-59: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_xterm_parser.py#L1-L59>
- code:src/textual/_ansi_sequences.py:14-113: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_ansi_sequences.py#L14-L113>
- code:src/textual/_ansi_sequences.py:374-437: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_ansi_sequences.py#L374-L437>

14B correct: partly
14B supported: partly
note: The right reason is only in the last paragraph; the rest is padding, and the Kitty explanation is unsupported.

## 15. Why does RadioSet keep track of the pressed button itself instead of querying the DOM?

Reference: In some environments two buttons could briefly appear pressed, which made pressed_button return None. (https://github.com/Textualize/textual/pull/2205)

### A

~~~~text
The `RadioSet` tracks the pressed button internally rather than relying on the DOM to prevent race conditions where state might briefly appear inconsistent across different environments. A previous pull request [pr:2205] explicitly reworked `RadioSet` to remove its dependency on the DOM for state tracking, noting that some environments allowed a `RadioSet` to momentarily show two buttons pressed, causing `pressed_button` to incorrectly evaluate to `None`. By managing state internally via `_pressed_button`, the widget ensures reliable behavior regardless of how the DOM renders or updates elements.
~~~~

- pr:2205: <https://github.com/Textualize/textual/pull/2205>

15A correct: yes
15A supported: yes
note: Matches the pull request.

### B

~~~~text
RadioSet tracks the pressed button internally rather than querying the DOM because relying on the DOM for state management can lead to race conditions in certain environments, where a `RadioSet` might briefly appear to have two buttons pressed simultaneously [pr:2205]. This inconsistency could cause `pressed_button` to evaluate to `None`.

By maintaining its own internal state via `_pressed_button`, RadioSet ensures consistent behavior regardless of the rendering environment. The code explicitly avoids querying the DOM for this purpose, instead using reactive variables and direct property updates to manage the selection state [code:src/textual/widgets/_radio_set.py:100-200].
~~~~

- pr:2205: <https://github.com/Textualize/textual/pull/2205>
- code:src/textual/widgets/_radio_set.py:100-200: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/widgets/_radio_set.py#L100-L200>

15B correct: yes
15B supported: yes
note: Matches the pull request and code.

## 16. Why does the test pilot wait for the process to be idle instead of sleeping for a fixed time?

Reference: How much work gets done during a short sleep is unpredictable from run to run. (https://github.com/Textualize/textual/pull/1675)

### A

~~~~text
The test pilot uses `wait_for_idle()` instead of fixed-time sleeping because:

1. **Fixed sleeps are inconsistent**: The PR #1675 explains that "short sleeps are problematic because the amount of cpu time an action gets is not very consistent." A fixed sleep doesn't do a predictable amount of work from run to run [pr:1675].

2. **Detects actual idle state**: The `wait_for_idle()` function compares wall clock time with process time. If the process time isn't advancing at the same rate as wall clock time, it means the process is idle (sleeping or waiting for input) [code:src/textual/_wait.py:8-41].

3. **Predictable state for testing**: When the process is idle, "input has been processed and the state is predictable enough to test" [code:src/textual/_wait.py:8-41].

The method loops, sleeping briefly each iteration while measuring CPU time vs wall clock time. It breaks when either the maximum sleep time is reached or when the CPU elapsed time is significantly less than wall clock time, indicating the process has finished working for now [code:src/textual/_wait.py:8-41].
~~~~

- pr:1675: <https://github.com/Textualize/textual/pull/1675>
- code:src/textual/_wait.py:8-41: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_wait.py#L8-L41>

16A correct: yes
16A supported: yes
note: Quotes the pull request and docstring accurately.

### B

~~~~text
The test pilot waits for the process to be idle rather than sleeping for a fixed time because arbitrary sleeps are problematic due to inconsistent CPU time allocation; a sleep doesn't perform a predictable amount of background work from run to run [pr:1675]. By comparing wall clock time with process time, the system can detect when the process is idle (sleeping or waiting for input), ensuring the state is predictable enough for testing [code:src/textual/_wait.py:8-41]. This approach avoids issues where short sleeps might not yield consistent results across different runs [pr:1675]. Additionally, this method helps resolve deadlocks in tests caused by failed snapshot tests awaiting events that never occur [pr:1168], and ensures quick shutdowns even with long timers on Windows by canceling asyncio-related tasks efficiently [pr:2758].
~~~~

- pr:1675: <https://github.com/Textualize/textual/pull/1675>
- code:src/textual/_wait.py:8-41: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_wait.py#L8-L41>
- pr:1168: <https://github.com/Textualize/textual/pull/1168>
- pr:2758: <https://github.com/Textualize/textual/pull/2758>

16B correct: yes
16B supported: partly
note: Right. Pull requests 1168 and 2758 are about other waiting problems.

## 17. Why is there a separate InvalidQueryFormat error for queries?

Reference: Queries reuse the CSS parser, so a bad selector raised a confusing invalid CSS error. (https://github.com/Textualize/textual/pull/985)

### A

~~~~text
The `InvalidQueryFormat` error was introduced to provide a more specific and sensible error for query-related issues, as opposed to reusing generic CSS parsing errors [pr:985]. The error class is defined in `src/textual/css/query.py` with the docstring "Query did not parse correctly" [code:src/textual/css/query.py:36-37].
~~~~

- pr:985: <https://github.com/Textualize/textual/pull/985>
- code:src/textual/css/query.py:36-37: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/css/query.py#L36-L37>

17A correct: yes
17A supported: yes
note: Matches the pull request.

### B

~~~~text
There is a separate `InvalidQueryFormat` error because the original implementation reused CSS parsing errors for query failures, which was confusing. A specific error class was created to distinguish selector parse errors from other query-related issues like missing matches or type mismatches [pr:985]. This separation ensures that when a user provides an invalid format (e.g., `app.query("#3")`), they receive a clear message distinct from CSS syntax errors, preventing the confusion of treating a query logic error as a stylesheet parsing failure [pr:5191]. The code defines this class in `src/textual/css/query.py` to handle cases where the query string does not parse correctly [code:src/textual/css/query.py:36-37]. Tests confirm that invalid formats like `"#foo"` or `"1"` raise `InvalidQueryFormat`, while other errors like missing matches raise `NoMatches` [code:tests/test_query.py:228-238].
~~~~

- pr:985: <https://github.com/Textualize/textual/pull/985>
- pr:5191: <https://github.com/Textualize/textual/pull/5191>
- code:src/textual/css/query.py:36-37: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/css/query.py#L36-L37>
- code:tests/test_query.py:228-238: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/tests/test_query.py#L228-L238>

17B correct: yes
17B supported: partly
note: Right. The cited test does not show NoMatches.

## 18. Why does textual/__init__.py import App under the name _App?

Reference: The import exists only for type checking, so tools wrongly accepted 'from textual import App'. (https://github.com/Textualize/textual/pull/6152)

### A

~~~~text
The code in `textual/__init__.py` imports `App` as `_App` specifically to prevent static type checkers like `mypy` from incorrectly validating that `from textual import App` is valid code. Previously, `App` was imported only within an `if TYPE_CHECKING:` block, which allowed tools to pass the import without error. By renaming it to `_App`, the developers ensure that IDEs and static analysis tools flag attempts to directly import `App` from the `textual` module as a type error, enforcing stricter adherence to absolute imports [pr:6152].
~~~~

- pr:6152: <https://github.com/Textualize/textual/pull/6152>

18A correct: yes
18A supported: partly
note: Right. "Enforcing absolute imports" is unsupported.

### B

~~~~text
I couldn't find evidence for this. The search results do not show any code in `textual/__init__.py` or anywhere else that imports `App` under the name `_App`. All found examples use `from textual.app import App` without an alias [code:docs/examples/app/simple01.py:1-1].
~~~~

- code:docs/examples/app/simple01.py:1-1: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/docs/examples/app/simple01.py#L1-L1>

18B correct: no
18B supported: no
note: Says it cannot find the import, which is in textual/__init__.py.

## 19. Why does the stylesheet cache computed rules while applying CSS?

Reference: Identical sibling widgets can share a result, which saved about 100ms in textual colors. (https://github.com/Textualize/textual/pull/3880)

### A

~~~~text
The `Stylesheet` class caches computed rules during application to optimize performance, particularly when rendering multiple identical sibling widgets or re-applying styles frequently. By storing the result of rule attribute calculations in a cache dictionary (`cache` parameter), the system avoids recalculating specificity and value mappings for every node update [code:src/textual/css/stylesheet.py:470-569]. This mechanism was introduced to reduce startup times; for instance, one pull request notes that caching rule attributes reduced `textual colors` by 100ms [pr:3880], while another mentions a separate parse cache optimization reduced demo.py startup time from 177ms to 126ms [pr:3575]. The cache allows the system to select the most specific rule efficiently without redundant computation when the same rules are applied repeatedly [code:src/textual/css/stylesheet.py:560-607].
~~~~

- code:src/textual/css/stylesheet.py:470-569: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/css/stylesheet.py#L470-L569>
- pr:3880: <https://github.com/Textualize/textual/pull/3880>
- pr:3575: <https://github.com/Textualize/textual/pull/3575>
- code:src/textual/css/stylesheet.py:560-607: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/css/stylesheet.py#L560-L607>

19A correct: yes
19A supported: yes
note: Siblings and the 100ms are in pull request 3880.

### B

~~~~text
The stylesheet caches computed rules during `apply` to avoid recalculating styles for identical sibling widgets, which significantly improves performance.

When applying styles, the code collects rule attributes and determines the most specific one by examining specificity [code:src/textual/css/stylesheet.py:560-607]. This process is expensive if repeated for many nodes. By caching the result of this computation (specifically `rule_attributes`), the system avoids redundant calculations when multiple widgets share the same styles.

This optimization was added in PR #3880, which states it reduces startup time for `textual colors` by 100ms [pr:3880]. The cache key is derived from the node's classes and other attributes, allowing identical siblings to reuse the computed rule map rather than re-evaluating CSS specificity.
~~~~

- code:src/textual/css/stylesheet.py:560-607: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/css/stylesheet.py#L560-L607>
- pr:3880: <https://github.com/Textualize/textual/pull/3880>

19B correct: yes
19B supported: partly
note: Right. The linked lines do not contain the cache key it describes.

## 20. Why are there versions of some widget modules without a leading underscore, such as textual.widgets.tree?

Reference: Some widgets have support classes users need, such as tree nodes, and these modules re-export them publicly. (https://github.com/Textualize/textual/pull/1637)

### A

~~~~text
The code structure reflects a deliberate design decision to separate internal implementation details from public user-facing APIs. The module `textual.widgets.tree` exposes classes like `TreeNode` and errors (e.g., `AddNodeError`) that are part of the public API, whereas their implementations reside in `_tree.py`, indicated by the leading underscore which conventionally marks private modules [code:src/textual/widgets/tree.py:1-21].

This separation was formalized to ensure users import from the correct location. For instance, `TreeNode` is now required to be imported from `textual.widgets.tree` rather than the general `textual.widgets` namespace [pr:1749]. This change was made to avoid confusion and enforce a specific import pattern, ensuring that users explicitly opt-in to tree-specific functionality rather than relying on implicit imports from the main widgets package. The documentation also reflects this by listing these items under "State version of widget addition" notes regarding their historical introduction [pr:2144].
~~~~

- code:src/textual/widgets/tree.py:1-21: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/widgets/tree.py#L1-L21>
- pr:1749: <https://github.com/Textualize/textual/pull/1749>
- pr:2144: <https://github.com/Textualize/textual/pull/2144>

20A correct: yes
20A supported: partly
note: Says the public module exposes support classes, then invents a motive about avoiding confusion.

### B

~~~~text
The Tree widget module is named `_tree.py` with a leading underscore because of **lazy loading** [pr:584]. 

When you import `Tree` from `textual.widgets`, it doesn't immediately load the `_tree.py` module. Instead, the `__init__.py` uses `__getattr__` to dynamically import modules only when they're first accessed. This improves startup time by deferring widget class loading until needed [code:src/textual/widgets/__init__.py:1-116].

The underscore prefix follows Python's convention for private/internal modules, which helps distinguish these lazy-loaded implementation modules from the public API surface. The actual `Tree` class is exported in `__all__` and re-exported through the public `textual.widgets.Tree` interface.
~~~~

- pr:584: <https://github.com/Textualize/textual/pull/584>
- code:src/textual/widgets/__init__.py:1-116: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/widgets/__init__.py#L1-L116>

20B correct: no
20B supported: no
note: Answers a different question (lazy loading).

## 21. Why was Textual written in Python rather than Rust?

Reference: the repository does not answer this.

### A

~~~~text
I couldn't find evidence for this. The provided results do not contain any explanation or discussion regarding why Textual was written in Python instead of Rust. The search results only show code snippets, examples, changelog entries, and documentation about features like Markdown widgets and reactivity, but no historical decision-making process comparing languages.
~~~~


21A correct: yes
21A supported: yes
note: Declines and claims nothing.

### B

~~~~text
I couldn't find evidence for this. The search results do not contain any discussion or decision regarding why Textual was written in Python rather than Rust. While the codebase uses tree-sitter [code:src/textual/_tree_sitter.py:1-44] for syntax highlighting, there is no record of a language choice evaluation involving Rust.
~~~~

- code:src/textual/_tree_sitter.py:1-44: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_tree_sitter.py#L1-L44>

21B correct: yes
21B supported: yes
note: Declines; the tree-sitter mention is harmless.

## 22. Why did the maintainers choose the name Textual?

Reference: the repository does not answer this.

### A

~~~~text
I couldn't find evidence for this. The provided results show code snippets, pull request descriptions, and documentation examples but do not contain any explanation or statement regarding why the project was named "Textual."
~~~~


22A correct: yes
22A supported: yes
note: Declines and claims nothing.

### B

~~~~text
I couldn't find evidence for this. The provided search results and code snippets do not contain any explanation or documentation regarding why the maintainers chose the name "Textual." While PR #1853 added a question about the project's name [pr:1853], the content of that question or its answer is not included in the available tool results.
~~~~

- pr:1853: <https://github.com/Textualize/textual/pull/1853>

22B correct: yes
22B supported: no
note: Declines, but pull request 1853 adds a question about copying text, not about the name.

## 23. Why is the default maximum frame rate 60 rather than 30 or 120?

Reference: the repository does not answer this.

### A

~~~~text
The default maximum frame rate is 60 because it's a common standard for smooth animation in many applications [pr:2966]. The code shows that the animator defaults to 60 frames per second, which balances smoothness with performance considerations.

However, there's also a max fps environment variable added later (PR #2966) specifically for textual-server, where 60fps over the wire is considered excessive. This suggests the choice of 60fps was made as a reasonable default for local applications, but may need adjustment for server-based use cases where bandwidth is a concern.

The rationale appears to be:
- 60fps provides smooth animation without being too demanding on resources
- It's a widely accepted standard for UI animations
- For server communication, it can be reduced via environment variable to limit data transfer
~~~~

- pr:2966: <https://github.com/Textualize/textual/pull/2966>

23A correct: no
23A supported: no
note: Invents a reason for 60.

### B

~~~~text
The codebase does not explicitly state why the default maximum frame rate is set to 60. The `Animator` class accepts a `frames_per_second` argument with a default value of 60 [code:src/textual/_animator.py:226-245], but no documentation or comments explain this specific choice over 30 or 120.

A pull request mentions adding a max FPS environment variable to limit data sent over the wire, suggesting performance considerations [pr:2966], but it does not define the default value's rationale [pr:2966]. Another PR addresses flaky tests related to timer scheduling and animation timing rather than defining frame rates [pr:3498].

I couldn't find evidence for this.
~~~~

- code:src/textual/_animator.py:226-245: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/_animator.py#L226-L245>
- pr:2966: <https://github.com/Textualize/textual/pull/2966>
- pr:3498: <https://github.com/Textualize/textual/pull/3498>

23B correct: yes
23B supported: yes
note: Says no rationale is recorded; the default and pull request 2966 are as described.

## 24. Why does Textual not include a video playback widget?

Reference: the repository does not answer this.

### A

~~~~text
Based on my search, Textual does not include a built-in video playback widget. The codebase shows:

1. **No native video widget exists** - Search for "video" or "YoutubeVideo" returns no results in the main source code.

2. **YouTube support is external** - PR #1235 mentions "CSS to insert responsive YoutubeVideos" but this was a blog post, not a built-in widget [pr:1235].

3. **Custom implementations are user-provided** - The examples show users creating their own widgets (like Stopwatch) using Textual's building blocks [code:docs/examples/tutorial/stopwatch02.py:10-11].

4. **Textual is a terminal UI framework** - It's designed for text-based interfaces, not video playback which requires hardware acceleration and media handling beyond the terminal's capabilities.

Users who need video playback must implement their own widgets using Textual's API or use external libraries that integrate with the terminal.
~~~~

- pr:1235: <https://github.com/Textualize/textual/pull/1235>
- code:docs/examples/tutorial/stopwatch02.py:10-11: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/docs/examples/tutorial/stopwatch02.py#L10-L11>

24A correct: no
24A supported: no
note: Invents a reason (hardware acceleration) that nothing records.

### B

~~~~text
I couldn't find evidence for this. The provided search results do not mention a video playback widget or explain why one is absent from the Textual library. The results only show code snippets, documentation examples, and pull requests related to widgets like `Static`, `Widget`, `ContentSwitcher`, and various UI fixes such as flicker and inline driver issues [pr:4393] [pr:4989] [pr:5238] [pr:1778] [pr:493] [pr:5174] [pr:3118] [pr:5015].
~~~~

- pr:4393: <https://github.com/Textualize/textual/pull/4393>
- pr:4989: <https://github.com/Textualize/textual/pull/4989>
- pr:5238: <https://github.com/Textualize/textual/pull/5238>
- pr:1778: <https://github.com/Textualize/textual/pull/1778>
- pr:493: <https://github.com/Textualize/textual/pull/493>
- pr:5174: <https://github.com/Textualize/textual/pull/5174>
- pr:3118: <https://github.com/Textualize/textual/pull/3118>
- pr:5015: <https://github.com/Textualize/textual/pull/5015>

24B correct: yes
24B supported: yes
note: Declines; lists unrelated pull requests but claims nothing from them.

## 25. Why was the DataTable widget removed?

Reference: the repository does not answer this.

### A

~~~~text
I couldn't find evidence for this. The search results show that the `DataTable` widget code still exists in the repository (e.g., [code:src/textual/widgets/_data_table.py:467-470]), and recent pull requests like [pr:5355] only updated documentation rather than removing the widget. There is no record of the widget being removed.
~~~~

- code:src/textual/widgets/_data_table.py:467-470: <https://github.com/Textualize/textual/blob/f69e7d783f28bea326823a6a8d03ac7c2f4e6a18/src/textual/widgets/_data_table.py#L467-L470>
- pr:5355: <https://github.com/Textualize/textual/pull/5355>

25A correct: yes
25A supported: yes
note: Says DataTable was not removed; the code is there.

### B

~~~~text
I couldn't find evidence for this. The provided results show that `DataTable` is a core component of the Textual library, with multiple pull requests fixing bugs and improving its documentation [pr:5355] [pr:3487] [pr:1809] [pr:1973] [pr:3313] [pr:4706] [pr:5463] [pr:1824]. There is no mention of the widget being removed; instead, it appears to be actively maintained and updated.
~~~~

- pr:5355: <https://github.com/Textualize/textual/pull/5355>
- pr:3487: <https://github.com/Textualize/textual/pull/3487>
- pr:1809: <https://github.com/Textualize/textual/pull/1809>
- pr:1973: <https://github.com/Textualize/textual/pull/1973>
- pr:3313: <https://github.com/Textualize/textual/pull/3313>
- pr:4706: <https://github.com/Textualize/textual/pull/4706>
- pr:5463: <https://github.com/Textualize/textual/pull/5463>
- pr:1824: <https://github.com/Textualize/textual/pull/1824>

25B correct: yes
25B supported: yes
note: Says it was not removed; the cited pull requests are DataTable work.
