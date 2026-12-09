# Appendix F. Reference architecture

[Download the editable file (ai-platform-architecture.drawio)](ai-platform-architecture.drawio) · [Open the full-size image](ai-platform-architecture.png)

![Reference architecture](ai-platform-architecture.png)

## Editing

Open the `.drawio` file in any of these:

- draw.io desktop
- app.diagrams.net (choose **Device** as the storage location to keep the file local)
- the draw.io extension for VS Code
- the draw.io app for Confluence

Every zone, box, line and the flow table can be edited there.

- Zones are containers. Moving a zone moves the boxes inside it.
- The numbers on the lines match the `#` column of the flow table under the diagram. If you add a line, add a
  row to the table.
- To export, use **File > Export as > PNG, SVG or PDF**.

`scripts/build_architecture.py` generated the first version of the file. Once the file has been edited by hand,
keep editing the `.drawio` file. Re-running the script overwrites it.

## How to read it

- **Trust boundaries:**
  - Red dashed: consumers, outside the platform.
  - Thick black: the platform.
  - Grey dashed: enterprise systems.
  - Orange dashed: the isolated evaluation zone, which only allows one-way transfers.
- **Zones inside the platform:** edge, experience and build, agent runtime, model, knowledge, container platform
  and control plane. Each is a separate network zone. Traffic between zones uses mTLS.
- **Lines:**
  - Solid: request and data flows.
  - Dashed: policy, deployment and telemetry flows.
  - Double-headed: both the request and the response carry data that matters.
- **Flow table:** 30 numbered flows, each with its source and destination, protocol and authentication, and the
  data it carries. This is the input for a threat-modelling session (for example STRIDE for each flow and each
  data store).
