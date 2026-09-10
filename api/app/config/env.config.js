import 'dotenv/config';

const {
  APP_SECRET,
  LOG_LEVEL,
  PORT,
  AUTH_USERNAME,
  AUTH_PASSWORD,
  AUTH_TOKEN_TTL,
  MONGO_CONNECTION_TYPE,
  MONGO_USER,
  MONGO_PASS,
  MONGO_HOST,
  MONGO_PORT,
  MONGO_DB,
  OCR_JOBS_COLLECTION,
  ASSETS_COLLECTION,
  OCR_PROCESSOR_URL,
  TWIN_TELEMETRY_URL,
  SEED_DEMO_DATA,
} = process.env;

const EIGHT_HOURS = 8 * 60 * 60;

const config = {
  app: {
    port: PORT,
    logLevel: LOG_LEVEL,
    secret: APP_SECRET,
    ocrProcessorUrl: OCR_PROCESSOR_URL,
    twinTelemetryUrl: TWIN_TELEMETRY_URL,
  },
  auth: {
    username: AUTH_USERNAME,
    password: AUTH_PASSWORD,
    tokenTtlSeconds: Number(AUTH_TOKEN_TTL) || EIGHT_HOURS,
  },
  seed: {
    demoData: SEED_DEMO_DATA === 'true',
  },
  db: {
    databaseURL: `${
      MONGO_CONNECTION_TYPE}${
      MONGO_USER}:${
      MONGO_PASS}@${
      MONGO_HOST}:${
      MONGO_PORT}/${
      MONGO_DB}?authSource=admin`,
    collections: {
      ocrJobs: OCR_JOBS_COLLECTION,
      assets: ASSETS_COLLECTION,
    },
  },
};

export default Object.freeze(config);
