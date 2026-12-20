import { VariantClient } from "./variant-sdk.mjs";

const apiKey = process.env.VARIANT_KEY?.trim();
const experimentId = process.argv[2]?.trim();

if (!apiKey || !experimentId) {
  console.error("Set VARIANT_KEY from SDK & integrations, then run node sdk/example.mjs <running-experiment-id>.");
  process.exitCode = 1;
} else {
  try {
    const client = new VariantClient({ baseUrl: "http://127.0.0.1:8000", apiKey });
    const userId = "sdk-example-visitor";
    const { variant } = await client.assign(experimentId, userId);
    console.log("Assigned variant:", variant);

    const event = await client.track({
      experimentId,
      userId,
      eventId: "sdk-example-conversion",
    });
    console.log("Tracked event:", event.event_type, event.event_id);
  } catch (error) {
    const status = error.status ? ` (HTTP ${error.status})` : "";
    console.error(`Request failed${status}. Check the local server, VARIANT_KEY and running experiment ID.`);
    process.exitCode = 1;
  }
}
