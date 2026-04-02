/**
 * Gr4vy Click to Pay - Configuration
 *
 * All options are documented inline. Set values appropriate for your environment.
 * Required fields are marked with [REQUIRED].
 * Toggle features with the boolean flags at the bottom.
 */

const gr4vyConfig = {
  // ─── Core / Required ──────────────────────────────────────────────────────

  /** [REQUIRED] Your Gr4vy instance identifier (e.g. "acme") */
  gr4vyId: "YOUR_GR4VY_ID",

  /** [REQUIRED] Environment: "sandbox" for testing, "production" for live */
  environment: "sandbox",

  /**
   * [REQUIRED] Short-lived JWT client token generated server-side.
   * Use the Gr4vy server SDK to generate this before page load.
   * @see https://docs.gr4vy.com/guides/payments/embed/quick-start/sdks
   */
  token: "YOUR_CLIENT_TOKEN",

  /** [REQUIRED] Transaction amount in minor units (e.g. 1299 = $12.99) */
  amount: 1299,

  /** [REQUIRED] ISO 4217 currency code (e.g. "USD", "GBP", "EUR") */
  currency: "USD",

  /** [REQUIRED] ISO 3166-1 alpha-2 country code (e.g. "US", "GB", "AU") */
  country: "US",

  /** [REQUIRED] CSS selector for the DOM element that hosts the embed */
  element: "#gr4vy-container",

  // ─── Payment Intent ────────────────────────────────────────────────────────

  /**
   * Controls what happens when the buyer completes the payment form.
   *  "authorize"  – Authorization hold only (capture separately).
   *  "capture"    – Authorize and capture immediately.
   *  "store"      – Store the payment method without a transaction.
   */
  intent: "capture",

  // ─── Buyer Identity ────────────────────────────────────────────────────────

  /** Gr4vy buyer ID to associate this payment with an existing buyer record */
  buyerId: null,

  /**
   * Your own identifier for the buyer.
   * Gr4vy will create/look up a buyer using this value.
   */
  buyerExternalIdentifier: null,

  // ─── Order / Transaction Metadata ─────────────────────────────────────────

  /**
   * Your internal order or transaction reference.
   * Returned on the transaction object for reconciliation.
   */
  externalIdentifier: null,

  /** Gr4vy merchant account ID. Use "default" or a specific account ID. */
  merchantAccountId: "default",

  /**
   * Cart line items surfaced in the Gr4vy dashboard and forwarded to
   * payment connections that support itemised data (e.g. PayPal, Klarna).
   * Each item: { name, quantity, unitAmount, discountAmount?, taxAmount?,
   *              externalIdentifier?, sku?, productUrl?, imageUrl?,
   *              categories?, productType? }
   */
  cartItems: [
    // {
    //   name: "T-Shirt",
    //   quantity: 1,
    //   unitAmount: 1299,
    // },
  ],

  /**
   * Arbitrary key/value pairs attached to the transaction.
   * Values must be strings.
   */
  metadata: {
    // order_id: "ORD-12345",
    // customer_tier: "gold",
  },

  /**
   * Shipping details ID (pre-created via the Gr4vy Addresses API).
   * Forwarded to connections that need a shipping address.
   */
  shippingDetailsId: null,

  /**
   * Descriptor shown on the buyer's bank/card statement.
   * { name?, city?, phone?, url?, mid? }
   */
  statementDescriptor: null,

  // ─── Payment Method Display ────────────────────────────────────────────────

  /**
   * Controls which stored / new payment methods are shown.
   *  "all"                   – All available methods (default).
   *  "addOnly"               – Only show the form to add a new method.
   *  "storedOnly"            – Only show previously stored methods.
   *  "supportsTokenization"  – Methods that support tokenisation only.
   */
  display: "all",

  /**
   * Whether to prompt the buyer to store their payment method.
   *  "ask"   – Show a "Save for later" checkbox (default).
   *  "force" – Always store without asking.
   *  false   – Never store.
   */
  store: "ask",

  /**
   * When true, the buyer must re-enter their CVV/CVC even for stored cards.
   */
  requireSecurityCode: false,

  /**
   * Indicates the context in which the payment is being made.
   *  "installment" | "moto" | "recurring" | "card_on_file"
   */
  paymentSource: null,

  // ─── Connection-level Options ──────────────────────────────────────────────

  /**
   * Pass connection-specific parameters, e.g. to forward custom fields to
   * an acquirer or gateway.
   * Shape: { [connectionId]: { [key]: value } }
   */
  connectionOptions: {},

  // ─── Localisation & Theming ────────────────────────────────────────────────

  /** BCP 47 locale tag used to translate the Embed UI (e.g. "en-US", "fr-FR") */
  locale: "en-US",

  /**
   * Custom font sources loaded into the Embed iframe.
   * Each entry: { src: "https://fonts.googleapis.com/css2?family=Inter" }
   */
  fonts: [],

  /**
   * Visual theme overrides applied to the Embed UI.
   * { fonts?, colors?, borderWidths?, radii?, spacings? }
   * @see https://docs.gr4vy.com/guides/payments/embed/options#theme
   */
  theme: {},

  // ─── Timeout ──────────────────────────────────────────────────────────────

  /**
   * Milliseconds to wait for a redirect/popup to return before showing an
   * error. Defaults to 3 minutes (180 000 ms).
   */
  popupTimeout: 180000,

  // ─── Device Fingerprinting ─────────────────────────────────────────────────

  /**
   * FEATURE FLAG – Fingerprint mode.
   *  "automatic" – Gr4vy loads the anti-fraud fingerprint library automatically.
   *                The collected value is stored at window.gr4vyAntiFraud.f
   *  "custom"    – You supply a pre-collected fingerprint string via
   *                `customFingerprintValue` below. No library is injected.
   *  "disabled"  – No fingerprinting (not recommended for production).
   */
  fingerprintMode: "automatic",

  /**
   * Only used when fingerprintMode === "custom".
   * Pass the fingerprint token/string you already collected from your own
   * anti-fraud library (e.g. Sift, Kount, Sardine, etc.).
   */
  customFingerprintValue: null,

  // ─── TAS – Token Authentication Service ───────────────────────────────────

  /**
   * FEATURE FLAG – Enable Mastercard Token Authentication Service (TAS).
   * When true, Gr4vy requests a cryptogram for each Mastercard Click to Pay
   * token before routing the transaction, providing the same level of
   * authentication as an EMV chip.
   *
   * Requirements:
   *  - 3-D Secure must be configured at merchant-account level (not connection).
   *  - Only applies to Mastercard Click to Pay cards.
   *  - Visa / Amex / Discover are not supported.
   */
  enableTAS: true,

  // ─── CAM – Card Authentication Method (3-D Secure) ────────────────────────

  /**
   * FEATURE FLAG – Enable 3-D Secure / Card Authentication Method (CAM).
   * When true, the embed will attempt 3DS authentication using the settings
   * configured on the connection in the Gr4vy dashboard.
   */
  enableCAM: true,

  /**
   * Fine-grained 3DS / CAM parameters forwarded to the 3DS server.
   * All sub-fields are optional; omit any you do not need.
   */
  threeDSOptions: {
    /**
     * Authentication indicator:
     *  "01" – Payment transaction (default)
     *  "02" – Recurring
     *  "03" – Instalment
     *  "04" – Add card
     *  "05" – Maintain card
     *  "06" – Cardholder verification
     */
    authenticationIndicator: "01",

    /**
     * Override the 3DS version negotiated by Gr4vy.
     * Acceptable values: "2.1.0", "2.2.0"
     * Leave null to let Gr4vy choose the highest mutually supported version.
     */
    version: null,

    /**
     * Whether to allow challenges to be suppressed (frictionless preference).
     *  true  – Request frictionless where possible.
     *  false – No preference (issuer decides).
     */
    challengeSuppressionIndicator: false,
  },

  // ─── Callbacks ────────────────────────────────────────────────────────────

  /**
   * Called immediately before Gr4vy creates the transaction.
   * Return an object with any of { metadata, externalIdentifier,
   * shippingDetailsId } to override those values at the last moment
   * (e.g. to inject a freshly-minted order ID).
   * May return a Promise.
   *
   * @param {{ transaction: object }} params
   * @returns {object|Promise<object>}
   */
  onBeforeTransaction: async function (params) {
    console.log("[Gr4vy] onBeforeTransaction", params);
    return {};
  },

  /**
   * Called when the buyer has finished interacting with the embed and the
   * transaction (or storage attempt) is complete.
   *
   * @param {{ transaction: object }} params
   */
  onComplete: function (params) {
    console.log("[Gr4vy] onComplete", params);
    const { transaction } = params;

    if (transaction.status === "capture_succeeded") {
      window.location.href = "/order-confirmation?id=" + transaction.id;
    } else if (
      transaction.status === "authorization_succeeded" ||
      transaction.status === "capture_pending"
    ) {
      window.location.href = "/order-confirmation?id=" + transaction.id;
    } else {
      console.error("[Gr4vy] Transaction failed:", transaction.status);
    }
  },

  /**
   * Called for every internal Gr4vy embed event.
   * Useful for analytics, logging, or reacting to intermediate states.
   *
   * Common event types: "formChange", "optionChange", "transactionCreated",
   * "transactionFailed", "navigationChange", "popupOpened", "popupClosed"
   *
   * @param {{ type: string, data: object }} event
   */
  onEvent: function (event) {
    console.log("[Gr4vy] event:", event.type, event);
  },
};

// ─── Export ─────────────────────────────────────────────────────────────────
// CommonJS / script-tag compatible dual export
if (typeof module !== "undefined" && module.exports) {
  module.exports = gr4vyConfig;
}
