# Sending queue for other integrations and automations

Mesh Radio Chat can transmit on behalf of automations and other integrations. It works the same way for every network in the chat. The chat decides whose turn it is, waits for a pause, sends the message and reports what happened to it.

**Nothing is sent without consent.** The administrator adds the source in *Settings → Sending queue* and chooses the channels or people it may reach, the hourly limit and its place in the order.

The actions can be called only by integrations, automations and administrators.

## Send a message

```yaml
action: mesh_radio_chat.send_message
data:
  message: "Water leak in the basement"
  source: my_integration   # optional; without it the message counts as an automation
  kind: alarm              # optional
  expires: 900             # seconds, 30 to 86400, default 600
  ref: leak-2027-01-01     # optional, your own number
response_variable: answer
```

| Field | Meaning |
| --- | --- |
| `message` | Text, up to the limit of the chosen network. |
| `source`, `kind` | Lower-case letters, digits and `_`, up to 40 characters each. |
| `network` | `meshcore`, `meshtastic` or `meshcom`. Narrows the allowed places. |
| `channel` or `person` | One of the allowed places. Without it: every place chosen by the administrator. |
| `expires` | After this time the message is not worth sending any more. |
| `ref` | Comes back in events. While the first message waits, the same `ref` does not create a second one. |

The answer contains `id`, `kind`, `state` and, after a refusal, `reason`. When the node is free, `state` can already be `sent`.

| Reason | Meaning |
| --- | --- |
| `not_allowed` | The administrator has not added this source or this place. |
| `too_long`, `empty` | The text does not fit or is empty. |
| `no_channel` | None of the chosen places exists now. |
| `limit` | Hourly limit reached. |
| `queue_full` | 50 messages from this source are already waiting. |

## Register your kinds

Do it once at start. The administrator then sees readable names instead of identifiers. The answer lists the kinds that may already transmit.

```yaml
action: mesh_radio_chat.register_messages
data:
  source: my_integration
  name: My integration
  kinds:
    alarm: Alarms
    report: Daily report
```

## Withdraw

`mesh_radio_chat.cancel_message` with `id`. Works until the transmission starts.

## Event `mesh_radio_chat_delivery`

Data: `id`, `ref`, `kind`, `state`, `reason`, `conv` (place), `count` (number of repeats heard), `final`.

| State | Meaning |
| --- | --- |
| `waiting` | In the queue. |
| `sent` | Transmitted. |
| `repeated` | Repeated by other nodes. |
| `delivered` | Confirmed. On a channel: at least one node repeated it. |
| `unconfirmed` | Transmitted, nobody confirmed. |
| `expired` | The time passed before its turn. |
| `cancelled` | Withdrawn. |
| `failed` | Not sent, see `reason`. |

After `final: true` nothing more comes. After a restart of Home Assistant only messages that are still valid and were not started are sent.
