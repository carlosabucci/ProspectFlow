# Prospecting

React dashboard preview, with settings, explicit confirmation, and an EventSource-fed activity panel. The read-only preview does not connect to the stream or allow starting and stopping workers. Graphs use distinct, finite samples from the current session; they do not show historical data.

The existing installed Flask UI and manual browser interstitial flow remain unchanged during the migration. The provider-backed job is never exercised by the React browser tests. Fixtures intercept both the start request and the event stream.

The reorder interaction takes inspiration from [Draggable Widget Grid by Carolina Raulino](https://21st.dev/@carolinaraulino/components/draggable-widget-grid). This implementation is native to the existing UI kit and does not include the third-party demo or source. It stores only card IDs in local browser preferences. The daily breakdown groups existing spreadsheets by their last modified date. Its row counts are not historical counts of individual lead captures.
