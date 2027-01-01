# Bot: rules and safety

[Polski](bot.md)

The bot is off after installation. Only a Home Assistant administrator can see it and set it up, on the **Bot** tab.

## Modes

When you open the tab for the first time, the bot asks what it should do. You can change the mode at any time.

| Mode | What is allowed |
| --- | --- |
| **Only replies** | Replies to words such as “test”. Controls nothing. |
| **Controls carefully** | Lights, switches, scenes, scripts, heating and more. Gates and blinds only with a code and on a channel with a secret key. Locks and the alarm are not available, also in scripts as far as the integration can see them there. |
| **Controls without limits** | All devices. Risky ones show a red warning and need “I understand the risk”. |

After a mode change, rules that no longer fit are turned off, not deleted. Each one shows the reason.

## What the bot never does, in any mode

- It does not write on the Public channel without separate consent in the rule. With consent it speaks there at most once every 5 minutes per rule.
- It does not carry out commands from Public or from channels with `#`. Anyone can write there, and everyone would see the code.
- On public channels, and privately to people who are not chosen, it does not tell about people, locations, locks, doors, windows, motion, the alarm, cameras or the calendar. It cannot recognise your own helper such as “someone is home”, so do not put one in such replies.
- It does not reply to another bot: it skips senders with the given text in the name and messages starting with 🤖.

## What the bot reacts to

A rule has one or more phrases separated by commas, e.g. “light on, turn on the light”. Any one of them is enough. The exact phrase counts, including accented letters. Letter case and the final punctuation mark do not matter. A control command must be the whole message.

## Distance

The `{distance}` insert tells how far the message came from, e.g. “about 86 km along the route”. In the rule you choose how to count: along the route (or a straight line if that is not possible), along the route only, or a straight line only.

| What is known | What the bot writes |
| --- | --- |
| positions of all repeaters on the route | “about 86 km along the route”, from repeater to repeater |
| positions of only some of them | “at least 80 km along the route” |
| position of the sender or the first repeater | “about 62 km in a straight line” |
| nothing certain | leaves the distance out, the rest of the reply stays |

- **The number is approximate.** Senders rarely share their position, so it is usually counted from the first repeater.
- **Where repeater positions come from:** their adverts, and also the official map when it is on (Repeaters → Database and map). When a code on the route matches several repeaters, the bot does not guess.
- **Your position** is used only if your node broadcasts it itself, rounded to whole kilometres. If you hide it, the route is counted only to the last repeater.

## Code

You make it up for each rule: 4–8 digits. It is written at the end of the command, e.g. “open gate 4821”.

- It protects against someone who knows the command but not the code.
- Everyone on that channel can see it, and it stays in the conversation history. Do not use your alarm or phone PIN.
- Without a code or with a wrong one, the bot stays silent and writes it to the log. After several wrong codes within an hour (3 to 10, 5 at first) the rule goes silent and you get a notification. Attempts by everyone count.

## Who may control

- **Privately:** only the people chosen in the rule. The device key counts, not the name, which anyone can type. A message carries only the key prefix, so when someone else matches it too, the bot refuses and notifies. Untick a lost device.
- **On a channel with a secret key:** anyone who has the key of that channel.

## How the bot knows it worked

The bot replies only after checking the effect. The `{result}` insert is:

| What it controls | What it checks | Example |
| --- | --- | --- |
| a light, switch, gate, lock | the state of that device for 10 seconds | “on”, “failed” |
| a script, scene, automation, button | nothing to check, it only knows that it started | “started” |
| anything with **Check the effect** on | the state of the chosen entity, 5 to 120 seconds | “confirmed: open”, “not confirmed: closed” |

The bot knows as much as Home Assistant does. If the expected state is already there before the command, the bot does nothing and writes “no change: open”. This matters for a one-button gate, because “open” would close an open gate. You can turn this off with **Do nothing if the state already matches**.

## Recordings

Anyone nearby can hear the radio. An encrypted message can be recorded and sent again, even without knowing what is in it. The code does not help, because it is inside the recording.

The bot detects this, on channels and privately. Every sent command works once and at most 5 minutes after sending, so the sender's device needs a correct clock. You can send the same command as often as you like, because each has a new time. Without a known sending time the bot does nothing.

Privately, the same command also runs at most once every 2 minutes. This covers a repeat sent because the confirmation did not arrive.

For important things use a channel with a secret key and a code.

## How the integration recognises risk

| Level | What |
| --- | --- |
| Normal | lights, fans, media players, vacuums |
| Caution | switches, buttons, heating, valves, sirens |
| Risk | locks, the alarm, gates and blinds |

The entity type in Home Assistant counts. The integration also looks inside scripts, scenes, automations, groups, areas, floors and labels, and checks them again before carrying out a command.

**It cannot detect everything**, for example:

- a door strike wired to an ordinary switch,
- an entity computed by a template and the target “all” (when you choose a script, you still get a warning that it contains a lock, the alarm or a gate),
- devices in a script made from a blueprint, when their list is computed only while it runs,
- the Public channel saved in the node under another name. The bot recognises it by its name, so do not change it.

An automation run by the bot carries out only its actions, without checking its conditions. A script is safer.

The decision and the responsibility are yours. If your alarm needs a PIN, run it with your own script.

## Example: living room light

1. Choose the **Controls carefully** mode.
2. Click **+ Add a rule**, then **Example: turn on a light**, choose a channel with a secret key and pick the lamp. **Kind** narrows the list.
3. **Try it now** turns the lamp on without transmitting.
4. Save. From now on “light on”, written on that channel from another device, turns the lamp on, and the bot replies whether it really did.
5. Use **Duplicate rule** and change the action to “turn off”.

## Log

The “Log” view shows whom the bot answered, whom it skipped and why. You can narrow it to one rule or one result. In “Bot settings” you choose how many entries to keep: 50 to 1000, 200 by default. You can clear the log there too.

Clearing does not reset the limits. To count them, the integration remembers the time, channel and sender of replies and of wrong code attempts for 26 hours, without the reply text.
