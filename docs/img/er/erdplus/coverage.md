| Table | Drawn as | Columns | Foreign keys |
|---|---|---|---|
| `SUPPLIER` | entity | ok | ok (0) |
| `AGGREGATOR` | entity | ok | ok (0) |
| `USER_ACCOUNT` | entity | ok | ok (4) |
| `CONSUMER_NOTIFICATION_CHANNEL` | multivalued attribute `NotificationChannel` of `USER_ACCOUNT` | ok | ok |
| `DISTRICT` | entity | ok | ok (0) |
| `MUNICIPALITY` | entity | ok | ok (1) |
| `PARISH` | entity | ok | ok (1) |
| `SUPPLY_SCHEME` | entity | ok | ok (0) |
| `PREMISE` | entity | ok | ok (2) |
| `CONSUMPTION_THRESHOLD` | entity | ok | ok (2) |
| `METER_MODEL` | entity | ok | ok (0) |
| `COMM_TYPE` | entity | ok | ok (0) |
| `GEOFENCE` | entity | ok | ok (0) |
| `TRANSFORMER` | entity | ok | ok (2) |
| `METER` | entity | ok | ok (3) |
| `SERVICE_REQUEST` | entity | ok | ok (3) |
| `HOLDING` | weak entity | ok | ok (2) |
| `BANK_ACCOUNT` | entity | ok | ok (1) |
| `TARIFF_TYPE` | entity | ok | ok (0) |
| `SUPPLY_CONTRACT` | entity | ok | ok (4) |
| `INVOICE` | entity | ok | ok (2) |
| `PAYMENT` | entity | ok | ok (2) |
| `SERVICE_TYPE` | entity | ok | ok (0) |
| `SERVICE_PURCHASE` | entity | ok | ok (3) |
| `ACCOUNT_FOR` | M:N relationship `ACCOUNT_FOR` | ok | ok |
| `TECHNICIAN_CATEGORY` | entity | ok | ok (0) |
| `DOCUMENT` | entity | ok | ok (3) |
| `FIELD_TASK` | entity | ok | ok (4) |
| `ATTACHMENT` | entity | ok | ok (1) |
| `AVAILABILITY` | weak entity | ok | ok (1) |
| `TASK_NOTE` | weak entity | ok | ok (2) |
| `IN_CATEGORY` | M:N relationship `IN_CATEGORY` | ok | ok |
| `AVAILABLE_IN` | M:N relationship `AVAILABLE_IN` | ok | ok |
| `NOTIFIES` | M:N relationship `NOTIFIES` | ok | ok |
| `TELEMETRY_PACKET` | entity | ok | ok (1) |
| `EVENT` | entity | ok | ok (3) |
| `LEADS_TO` | M:N relationship `LEADS_TO` | ok | ok |
| `METER_INSTALLATION` | entity | ok | ok (4) |
| `LOAD_SHED_ORDER` | entity | ok | ok (2) |
| `REMOTE_COMMAND` | entity | ok | ok (4) |
| `COMMAND_ATTEMPT` | weak entity | ok | ok (1) |
| `METER_CONNECTED_PHASE` | multivalued attribute `ConnectedPhase` of `METER` | ok | ok |
| `OBIS_CODE` | entity | ok | ok (0) |
| `VEE_RULE` | entity | ok | ok (0) |
| `VEE_RUN` | entity | ok | ok (0) |
| `RAW_READING` | weak entity | ok | ok (3) |
| `VALIDATED_READING` | weak entity | ok | ok (3) |
| `READING_EDIT` | weak entity | ok | ok (4) |
| `RULE_FOR` | M:N relationship `RULE_FOR` | ok | ok |
| `METER_AGGREGATE` | weak entity | ok | ok (2) |
| `TRANSFORMER_AGGREGATE` | weak entity | ok | ok (2) |
| `TRANSFORMER_CURRENT_STATE` | weak entity | ok | ok (2) |
| `PORTFOLIO` | entity | ok | ok (1) |
| `INCLUDES` | M:N relationship `INCLUDES` | ok | ok |
| `GDPR_REQUEST` | entity | ok | ok (4) |
| `AUDIT_LOG` | entity | ok | ok (1) |
