# Sending queue for other integrations and automations

Mesh Radio Chat can transmit on behalf of automations and other integrations. It works the same way for every network in the chat. The chat decides whose turn it is, waits for a pause, sends the message and reports what happened to it.

**Who decides what.** Your integration says where a message goes: the network and the channel or person. The queue decides only which message goes first and, when a network has several nodes, which node sends it.

**Nothing is sent without consent.** The administrator adds the source in *Settings → Sending queue*, sets its place in the order and the hourly limit, and may allow open channels, which everyone reads. Other integrations cannot transmit in MeshCom, because the messages would carry the owner's callsign.

Your integration should also work without this chat: if the `mesh_radio_chat.send_message` action does not exist, does not answer within a few seconds or refuses with `not_allowed`, send directly through the integration of the network.

The actions can be called only by integrations, automations and administrators.

## Send a message

```yaml
action: mesh_radio_chat.send_message
data:
  message: "Water leak in the basement"
  network: meshcore        # optional
  channel: Family          # or person
  region: pl               # optional, MeshCore only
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
| `network` | `meshcore`, `meshtastic` or `meshcom`. Without it: every network that has this channel or person. |
| `channel` or `person` | Required. The name of a channel, or the name or key of a person. Call the action once for every channel. |
| `region` | MeshCore only: the region of this message on a channel, for example `pl`. Without it: the region set in the chat. |
| `expires` | After this time the message is not worth sending any more. |
| `ref` | Comes back in events. While the first message waits, the same `ref` does not create a second one. |

The answer contains `id`, `kind`, `state` and, after a refusal, `reason`. When the node is free, `state` can already be `sent`.

| Reason | Meaning |
| --- | --- |
| `not_allowed` | The administrator has not added this source. |
| `not_open` | Everyone reads this channel and the administrator has not allowed that. |
| `blocked` | MeshCom does not accept messages from other integrations. |
| `no_place` | No channel or person given. |
| `too_long`, `empty` | The text does not fit or is empty. |
| `no_channel` | No node has this channel or person. |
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
    alarm:
      name: Alarms
      place: urgent
    report: Daily report
```

Up to 20 kinds. Each is a separate row that the administrator can move. `place` is only a suggestion for a new row: `urgent` (above conversations), `normal` (above the bot, the default) or `low` (below the bot).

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
