# About {#about}
> what it is, installation, first steps

Chat from the MeshCore network in Home Assistant: channels, private conversations, nodes, repeaters and a bot. Messages travel by radio, without the internet. The MeshCore integration runs the radio, this one adds a comfortable view.

An unofficial project, written together with AI. [What’s new](https://github.com/agrestbobo/ha-mesh-radio-chat/releases) · [GitHub](https://github.com/agrestbobo/ha-mesh-radio-chat) · [Report a bug](https://github.com/agrestbobo/ha-mesh-radio-chat/issues)

## First steps {admin}

1. Connect a node in the MeshCore integration. Channels and contacts appear here by themselves.
2. In [Settings → Accounts](#settings) pick a person and tick the channels they may see. Without it a regular account sees nothing.
3. Set a signature there too, and a phone if that person wants notifications.
4. In [Nodes](#node) make a backup following the “Node backup” card. Without it a broken node cannot be rebuilt.
5. The bot is off until you [set it up](#bot).

## Installing on another Home Assistant {admin}

1. First install the MeshCore integration, version 3.0 or newer, and connect it to a node.
2. **Settings → Marketplace → Add from link**, paste `https://github.com/agrestbobo/ha-mesh-radio-chat` and install. In Home Assistant older than 2026.11 use HACS, custom repositories.
3. Restart Home Assistant.
4. **Settings → Devices & services → Add integration → Mesh Radio Chat + Bot** and pick the node.

The oldest supported Home Assistant is 2025.8.

## Updating {admin}

Install the new version and restart Home Assistant. History, accounts, settings and bot rules are kept. Open pages show a bar saying “A new version is ready” with version numbers. Click **Refresh** on it. **Later** hides it until the page is opened again.

Before each new version the chat keeps a copy of its settings. Restore it in [Settings → Integration](#settings).

## Who sees what

- A Home Assistant **administrator** sees all channels and private conversations, and the tabs Bot, Nodes, Repeaters and Settings.
- A **regular account** sees only the channels ticked by an administrator, and only the chat.
- A new channel is first visible only to administrators.

This is convenience, not protection from people at home: a Home Assistant account has other ways to reach MeshCore.

## Several nodes in one chat {admin}

1. Add the next node to the MeshCore integration. This connects it to Home Assistant, but the chat does not use it yet.
2. Open **Settings → Devices & services → Mesh Radio Chat + Bot → three-dot menu → Reconfigure** and select the nodes the chat should use. Shortcuts to both places are in [Nodes → + Add a node](#node).

Conversations from both nodes are on one list, and a message heard by both is shown once. When writing you choose which node sends. When only some nodes have a channel or a person, the list and the conversation header show the name of that node. Two of your nodes writing to each other are two private conversations, one from each side. Each one sends on its own, so when one loses power, the other keeps working. History, settings and bot rules stay.

To disconnect a node, clear it in the same place first and only then remove it from MeshCore. The history stays. A conversation between your own nodes, held from the disconnected one, leaves the list and the search when one node is left in the network. You will find it in **Settings → History**. It returns to the list when you add that node again. The chat never passes messages from one node to the other by itself.

## Where messages are kept and what uses the internet

Messages are in Home Assistant’s files and its backups. They go to no service. Only these use the internet: asking for the exact time once a day, the repeater list from the official map (if you turn it on) and the map background (if you turn it on). The map in **Nodes → Position** is Home Assistant’s own and loads its background as soon as you open the section.

# Chat {#chat}
> conversations, messages, person menu

## The list

### Every network and the network choice

Shown when the chat has nodes from more than one radio network. Narrows the list to one of them. Conversations then carry a network mark, and below the “Write” field you can see which node and network you send through. A channel with the same name in two networks is two separate conversations, with separate access.

### All, New, Private

List filters. “New” shows conversations with unread messages, without muted ones. “Private” means conversations with people and channels with a secret key.

### Icon before the name

A person means a conversation with one contact. A group means a channel with a secret key. A megaphone means a channel anyone in the network can read.

### Search messages

Searches from two letters, in the text and sender names, in every conversation you can see. Clicking a result opens the conversation at that message and outlines it for a moment. Shows the 60 newest results.

### Dates

Opens “From” and “To”. Limits the search to those days. With no word typed it lists all messages from those days. A second click clears the dates.

### Groups: Mine, Private, Public, Test

Click a group heading to fold or unfold it. Next to the name are the number of conversations and the number of new messages. You move conversations to “Mine” yourself, in **My chat → Groups and order**. There you also choose whether the newest are on top or your own order applies. In your own order you can also drag conversations on the list with the mouse. A fresh message from the alarm channel is always at the very top, in red.

:: Who sees it: only you

### Search this conversation (magnifier)

The magnifier is next to the conversation name. It searches from two letters, ignoring case and accents, in older messages too. It starts from the newest; ▲ and ▼ go to the earlier and the later one. Enter goes back, Esc and ✕ (“Close search”) close it. When there is nothing, “Search all conversations” moves the text above the list.

:: Who sees it: only you

### Mark all as read

Clears the unread counts in all conversations. The messages stay.

:: Who sees it: only you
:: Undo: not possible

### + or New conversation or person {admin}

The round **+** button above the list opens a window with two parts:

- **Write to:** people added to the node you have no conversation with yet. A click opens the conversation.
- **📌 (Pin to the list):** the person is on the left at once, in the “Private” group, even before either of you wrote. A second click (**Unpin from the list**) takes them off. Only you see it and nothing is transmitted. When the person is no longer on the node, the empty conversation disappears.
- **New people:** heard but not added, the most recently heard on top. **Add** saves the person on the node.

Someone you already talk to shows up once you type the name, with **Open conversation**. Someone missing? They appear once they send an advert.

### Conversation list width

On a wide screen, drag the line between the list and the conversation. A double click restores the default width. Each device remembers its own. On a very wide screen the conversation is a column next to the list, and **My chat** opens beside it. The line between the conversation and the panel on the right works the same way.

### Always show on the right (📌)

On a very wide screen the pin in the conversation header opens the **Fixed panel on the right** with that conversation, while you browse the rest on the left. You can read and write in the panel. The field always shows who you are writing to.

- **Change what is shown here (⇄):** another **conversation** or a **Home Assistant view**, for example cameras or weather. You choose the view from your dashboards and arrange it as usual.
- **Close the panel on the right (✕):** back to one conversation.
- A message in the panel counts as new until you click the panel or start writing.
- The same conversation does not open on both sides: clicking it on the list moves the cursor to the panel.
- **My chat** opens over the panel for a moment. When the window is too narrow, the panel hides and returns once there is room.

The same setting is in **My chat → Panel on the right**, where you can choose a view straight away, without pinning a conversation. The choice is remembered by this device, not by the account.

### The @ badge

Among the unread messages is one with the name of your node, your repeater or your own word (“someone writes about you”). In the conversation it has a frame, and the word is highlighted. Add words in **My chat → Notifications and sound**.

## Writing

### The “Write” field and Send

Sends the message to the open channel or person. The counter shows how many bytes it takes with your signature: an accented letter is 2, an icon usually 4. A message that is too long cannot be sent. Unsent text stays when you open another conversation.

:: Who sees it: everyone on that channel. The whole network reads # channels and Public
:: Undo: not possible, a radio message cannot be recalled
:: Transmits: yes

### Emoji

Opens icons: recent ones, your own and ready-made groups. Your own are on the ⭐ tab. Add them there or in “My chat”.

### Sends via

Visible only with several nodes. Chooses which node sends your messages in this conversation.

## Next to a message

### Hops, received directly, details

A click opens a bubble: the route through repeaters, distance, signal (SNR) and the map. Close it with ✕, another click or Esc. “Sender’s clock” appears only when it is wrong by more than 5 minutes. The time next to a message is always the time it was received, so a wrong clock elsewhere mixes nothing up. Clicking a repeater in the route tells who it is and how the chat knows it.

### Show on the map

Draws the message’s way through repeaters with a known position. A dotted line means there was a repeater in between whose position is unknown.

### Reply

Puts that person’s name at the start of the text field. Sends nothing. In Meshtastic a reply points to a particular message: you see it above the field, and ✕ (Do not reply to this message) removes it. The recipient sees it as a quote, and clicking a quote scrolls to the original.

### Copy

Copies just the text of the message.

### Repeated by, delivered, no confirmation

The state of your message. On a channel you see which repeaters repeated it. “Nobody repeated it” does not mean nobody received it: someone nearby may have heard it directly. In a private conversation “delivered” is a confirmation from the other device. On a channel Meshtastic only says “someone repeated it”, without a name, and the chat gives the reason when delivery fails. Icons under a bubble are reactions of others.

### Send again

Transmits the same message once more. Appears when nobody repeated it or the other side did not confirm.

:: Transmits: yes

### New, Latest and Earlier messages

When unread messages do not fit on the screen, the conversation opens at the first of them. Above it are one earlier message and the word “New” with a line. Only messages you reached count as read, so next time you start from the same place. **Latest** goes to the very bottom and marks everything as read. The frame of a new message fades shortly after it is read, and the “New” line stays until you leave the conversation.

**Earlier messages** adds the next batch of older ones at the top.

### Delete from history {admin}

In the message details. Deletes one message from Home Assistant. Other people in the network still have it.

:: Who sees it: all accounts
:: Undo: not possible

## Person menu

Click the name above a message.

### Add contact {admin}

Saves the person on the node so you can write to them privately. When several people share a name, choose by key.

:: Who sees it: all accounts, the node is shared
:: Undo: “Remove the contact”

### Send advert {admin}

Announces your node to the whole network. The other person needs it to add you. The button rests for a minute after use, because the whole network repeats every advert.

:: Transmits: yes

### Write privately {admin}

Opens a private conversation with that person.

### Where this person is: Show on the map

Shows the position this person gives in their advert. When there is none, the button says “approximate” and the map shows the first repeater on this message’s route, because it heard the person directly. There is no button when the chat knows neither place or is not sure which repeater it was. Transmits nothing.

### Show messages from this person

Lists all their messages from the conversations you can see. You can narrow them by date.

### Hide this person

Their messages disappear from channels, are not counted as new and give no notifications. Nothing is deleted. Below the conversation you see how many are hidden, and “Show” brings them back for a moment. It goes by name, so after a rename the person is visible again. It also applies to the alarm channel.

:: Who sees it: only you
:: Undo: My chat → Hidden people → Show

### Remove the contact {admin}

Deletes the person from the node’s list. You cannot write to them privately until you add them again. Their channel messages stay visible and the private conversation stays in history. The contact may return by itself when the node hears their advert, if automatic adding is on in Nodes.

:: Who sees it: all accounts
:: Undo: add again once the node hears that person
:: Transmits: no

# My chat {#mine}
> look and notifications, only for you

The framed button in the top right corner of a conversation. These are settings of the whole chat, only for your account, on all your devices. The exception is sound, which is set separately on each device.

## Look {#mine.look}

### Text size

Changes the size of message text, from 14 to 24 pixels.

### Theme background

The chat shows the same background your theme uses on dashboards. The switch appears only when your theme has one.

:: Who sees it: only your account

### Hops, route and SNR next to messages

Off hides the technical details. The text and time stay.

### Distance next to messages

Shows roughly how far away a message came from. It is counted along repeaters, usually from the first one.

### Signal colour

A dot next to SNR: green strong, yellow good, orange weak, red on the edge. It is only about the last leg, to your node.

### Colours: mine, others’, new, alarm

Your own bubble colours. **Restore theme colours** undoes them all.

### Emoji under the “Emoji” button

Your own emoji, on the ⭐ tab under the Emoji button. **Add** opens a field where you type or paste one or several. Clicking an emoji, **Remove emoji**, removes it from here.

## List and counters {#mine.list}

### Collapse conversations without new messages

A conversation with nothing unread takes one line, without a preview.

### Enter sends the message

On a computer only. Shift + Enter makes a new line. On phones and tablets Enter always makes a new line.

### Show at start

Which list filter is on when the chat opens.

### Number of new messages in the sidebar

What to count next to “Radio chat”: everything not muted, private and alarm, private only, or nothing.

## Panel on the right {#mine.side}

What always shows on the right on a very wide screen: **Nothing**, a **Conversation** or a **Home Assistant view**. Then choose which one from the list. You see the panel once you close “My chat”. The 📌 pin in the conversation header is a shortcut, and the ⇄ button in the panel changes the content too. More under “Always show on the right”.

## Groups and order {#mine.order}

All conversations in their groups. Drag them by ⠿, or on a phone use the arrows, **Move up** and **Move down**. The field next to a conversation moves it to another group, and the one next to a group name chooses the order: newest on top or your own. **Group up** and **Group down** move the whole group.

## Conversations {#mine.talks}

A table of all conversations, hidden ones too. The one open now is highlighted. Move a conversation to another group under **Groups and order**.

### Normal, Muted, Hidden

- **Normal:** counts as new.
- **Muted:** at the end of the list, not counted.
- **Hidden:** disappears from the list. Bring it back here by clicking “Normal”. A hidden alarm channel still appears when a message arrives.

### Notification switch in a row

Visible once an administrator assigned you a phone. It alone decides about notifications from that conversation, also a hidden or muted one. At first, direct messages, channels with a secret key and the emergency channel are on, public channels off.

### Sound in a row and “whole group”

Chooses the conversations that play a sound for a new message. **Whole group** selects all of them, those added later too. Muted and hidden conversations stay silent, and the emergency channel always plays unless you mute it. When sound is off, **Turn the sound on** enables it on this device.

:: Who sees it: only you, on this device

### Delete the conversation {admin}

Below the table when a private conversation is open. Deletes its whole history from Home Assistant. The contact stays on the node, and a new message from that person starts the conversation afresh.

:: Who sees it: it disappears for all accounts
:: Undo: not possible

## Notifications and sound {#mine.notify}

What tells you about a new message: the phone when the chat is closed, and a sound when it is open. Set single conversations under **Conversations**.

### Sound, Volume, Listen

A short sound for a new message while the chat is open. Off at first. The settings stay on this device, so a tablet can be silent while a computer plays. **Normal** and **Emergency** play both sounds as a trial. Your own messages are always silent. After a page reload the browser allows sound only after the first click.

### Phone notifications

An administrator assigns the phone. Here you choose what to be notified about. You can reply or mark as read straight from the notification. One conversation sends at most 5 notifications a minute, then a single summary. The emergency channel has no limit.

### Direct messages {admin}

Turns all private conversations on or off at once, and decides about new people. When they differ, the switch stands in the middle. The text below, e.g. “on: 1 of 2”, opens a list of people with their switches.

Turn the emergency channel on and off under **Conversations**.

### A different sound on the phone

On Android, ordinary messages and the emergency channel are two separate notification categories, so each can have its own sound. A category appears on the phone after its first notification.

1. Home Assistant app → **Settings → Companion app → Notification channels**.
2. Choose **Radio chat** or **Emergency channel**.
3. Tap **Sound** and choose your own.

Everyone sets it on their own phone. Menu names may differ slightly. On an iPhone the chat uses the usual notification sound.

### When someone writes about me

Works when someone writes one of the names on a channel you can see.

- **Notify the phone:** also from a muted channel and one with its switch off.
- **Play a sound:** only on this device. Also from a channel that does not play itself, but not from a muted one.

Names:

- **From nodes and repeaters, automatic:** names of your nodes and of the repeaters added in the MeshCore integration. They must be separate words.
- **These words too:** up to 10 of your own, from 3 characters, e.g. a call sign or your town. A part of the name is enough: “sq3i” also finds “SQ3I-ANA” and “sq3itest”. Letter case and accents do not matter.

About a repeater name or your own word, a notification comes at most once in 5 minutes per channel. Without a phone the words work too: the message gets a frame and the channel the @ badge.

### Include similar characters

In names with a digit people often mix up similar characters. The **?** button shows the list of similar characters:

- 1 and I: “SQ31” is also “SQ3I”.
- small l and I: “SQ3l” is also “SQ3I” when the rest is in capitals.
- 0, O and Ø: “SP3O”, “SP30” and “SP3Ø” are the same.
- a space, hyphen, underscore, dot or slash inside: “SQ 3I”, “SQ-3-I”.
- Cyrillic letters that look like Latin ones.

SQ3L and the pairs 5 and S, 8 and B, 2 and Z, U and V are not replaced, because that can be someone else’s call sign.

### When a chosen person writes

Plays a sound on every channel, also one that does not play itself. Type the name as you see it in the chat. Visible when sound is on, and it works only on this device.

### Notify about a missing node and failed messages {admin}

When the node stops working, and about your messages that could not be sent.

### Notify about new node and repeater firmware {admin}

One notification per version. The MeshCore integration checks the versions. The chat installs nothing.

## Hidden people {#mine.put}

This section appears once you hide someone. **Show** brings their messages back.

# Bot {#bot} {admin}
> rules, modes, safety

The bot replies to words you choose and, if you allow it, controls the home. It is off after installation. [Full rules with examples](https://github.com/agrestbobo/ha-mesh-radio-chat/blob/main/docs/bot.en.md)

## The bot replies

The main switch. Green dot: the bot works, and the number of working rules is under the name. Orange: on, but no rule works. Grey: off, it transmits nothing and the rules stay.

## Mode: Only replies, Controls carefully, Controls without limits {#bot.may}

- **Only replies:** answers words, controls nothing.
- **Controls carefully:** lights, scenes, heating and the like. Gates and covers only with a code and on a channel with a secret key. Locks and the alarm are unavailable.
- **Controls without limits:** everything, asking for consent for risky things.

Rules that do not fit the new mode are turned off, not deleted.

## Add a rule

The ready-made reply to a test, the empty rule and the light example each start a new rule. Nothing works until you save it and turn it on.

## A rule {#bot.rule}

Rules are on the list on the left and the open one is on the right. Green dot: the rule is on, grey: off, orange: needs a look. The switch next to the name of the open rule works at once, without “Save rule”.

### Where it listens

Channels the rule works on, and private messages. When controlling, public channels are not offered, because anyone can write there.

**Public** needs separate consent. The bot speaks there at most once every 5 minutes per rule.

### Who may write privately

The list shows people saved on the node, the selected ones first. With nobody chosen, anyone who writes privately can get a reply, but nobody can control. The device key counts, not the name. Untick a lost device.

### When and what it reacts to

Phrases separated by commas, one is enough. Accents count, letter case and the final mark do not. A control command must be the whole message.

### What it does, Action and Try it now

Choose a device, scene, script or automation and what it should do. **Try it now** really does it, but transmits nothing. For a script or an automation you see a warning when it contains a lock, the alarm or a gate, and when that cannot be checked. The decision is yours.

### Code

Your own, 4–8 digits, added at the end of the command. Everyone on the channel sees it, so do not use your alarm or phone PIN. After several wrong codes within an hour the rule goes silent; set the number in Limits. **Remove code** takes it off the rule.

### Check the result

The bot waits until the chosen entity shows the expected state, e.g. a gate sensor, and only then replies “confirmed”. “Do nothing if the state already matches” protects a one-button gate from closing when open.

### Reply and inserts

Buttons with a plus insert the sender, time, hops, route, SNR or distance. In “+ Home Assistant state” choose an entity, and **Insert state** adds its state. Below you see a preview and the length. The bot shortens a reply that is too long.

### Limits of this rule

- **Reply up to:** how many hops. Higher: distant senders get a reply too.
- **Wait randomly up to:** so it does not transmit together with another bot.
- **Pause between replies** and **Most per day:** separately on each channel.
- **Same person again after:** 0 means no waiting.
- **Longest reply:** a shorter one is more likely to arrive.
- **Wrong codes per hour** (when the rule controls something)**:** after that many the rule goes silent for an hour, also for the right code. From 3 to 10, 5 at first. Attempts by everyone count, also under a changed name.

### Replies from node

Visible with several nodes. By default the one that heard the question replies.

### Save rule, Duplicate rule, Delete rule

Saving takes effect at once. Duplicating makes a copy without the code and without risk consents. Deleting asks first and cannot be undone.

## Do not reply to senders with this text in the name {#bot.skip}

Protects from two bots answering each other forever. The bot also skips messages starting with 🤖.

## Notify about control {#bot.notify}

When someone controls your home over radio, administrators get a separate notification: who, what and with what result. It replaces the ordinary notification about that message. There is also a warning when a rule goes silent after wrong codes, and when the bot refuses a command because someone else matches the key prefix of an allowed person. On at first.

## Log and Clear the log {#bot.keep}

What the bot did or did not do, and why. Filter by rule and result, or click “Whole log of this rule” in a rule. Clearing removes the entries, but rule limits still count.

# Nodes {#node} {admin}
> state, contacts, route, power, backup, network traffic

## The node tile and Add a node

The tile shows which node you are on. Everything in the frame below is about that node, also under **Network traffic**.

Green dot: the node works and nothing waits. Red: it is not connected or something is to be done, and the text under the name says what. Repeaters work the same way.

**+ Add a node** shows two steps with buttons: **Open MeshCore**, **Open Meshtastic** or **Open MeshCom**, where you add the node to Home Assistant, and **Open the chat integration**, where you select it under Reconfigure.

## State and clock {#node.state}

### New firmware, Skip this version

A box and an orange dot (“New firmware is available”) next to the tab when a node or a repeater runs older firmware than the latest. “What is new” opens the release notes. **Skip this version** hides the box until the next one, just like in Home Assistant. The chat installs nothing.

### Set clock

Writes Home Assistant’s time to the node. The sending time others see depends on it.

### Send advert

Announces your node. Once in a while is enough.

:: Transmits: yes

### Restart node

Restarts the node. For a dozen seconds the chat is disconnected and messages from that time may be lost.

### The node has a battery

The same for a node connected to Home Assistant. Turn it off when it runs only from a power supply: the battery percentage disappears from the tile, the dashboard card and the measurements.

:: Transmits: no

### Copy the node link

A link that starts with `meshcore://`. Whoever opens it in the MeshCore app adds your node to contacts. If you share your position in adverts, it is in the link too.

## Contacts {#node.contacts}

### New, Hide

A person the node has just heard for the first time is shown above the list for 15 minutes, with an Add button. **Hide** removes them from here. They stay on the “Heard” list.

### Saved and Heard

“Saved” are in the node’s memory. “Heard” were only heard on the air. Filters and sorting apply to the open list. “Heard” next to a repeater means its last advert or the last packet it passed on, whichever is later.

### Sort

Heard most recently, heard longest ago, by name or nearest. Each of the two lists keeps its own order.

### Add

Saves a heard one on the node.

### Details (arrow)

Shows the key and buttons: “Check the route” for a repeater, “Show on the map” if it gives a position, and “Remove the contact” for a saved one.

### Show to neighbours and Copy link

Two ways to give someone a saved contact. **Show to neighbours** sends its advert to those who hear you directly. **Copy link** gives a text to paste into any message, without radio.

:: Transmits: only “Show to neighbours”

### Tidy up: Not heard for and Select

Unfolds below the saved list. Selects repeaters and other devices not heard for the chosen time. People are not selected, and repeaters added in MeshCore cannot be.

### Remove selected

Deletes the chosen contacts from the node, after confirmation. Conversation history stays.

:: Undo: add again once the node hears them

### Add heard contacts automatically

- **All:** the node saves everyone it hears.
- **People only:** the list does not fill up with repeaters; their names still show in routes.
- **Chosen kinds:** you tick people, repeaters, rooms and sensors separately.
- **None:** you add them yourself, and removed ones do not return.

## Readings {#node.measures relay.measures mt.measures cm.measures}

Tiles in groups: power, radio, traffic, operation, and with a sensor connected also surroundings. A touch opens a chart for a day, 7 days, 30 days or a year. A vertical line is a restart.

Home Assistant records the data from the entities of the MeshCore integration, the chat asks for nothing extra. If something is missing, check that the entity is not disabled. For a repeater the readings come as often as you set “Telemetry Refresh Rate” in the MeshCore integration.

- **Received and sent:** per hour or per minute, so a restart does not spoil the chart.
- **Damaged:** the part of packets that arrived unreadable.
- **Busy sending:** in Europe the limit on the usual MeshCore frequency is 10% of the time.

## Signal strength {#node.signal}

SNR chart of the most often heard repeaters for 24 hours, 3 or 7 days, as your node hears them. Higher is better. A day is shown in 15-minute steps, longer periods by the hour. Hover or touch to see the values of that moment.

A gap in the line means nothing came from that repeater. Below the chart you then see “last heard”.

**Noise floor** underneath shows why repeaters disappear: the lower, the quieter, and weaker stations can be heard. A jump up is usually interference from nearby: a TV, a power supply, an LED lamp. Moving the antenna 2–3 metres away helps.

## Who is nearby {#node.near}

**Ask around:** the node asks which repeaters and room servers hear it directly and collects answers for several seconds. “We hear it” and “it hears us” are the strength both ways. If the second is much weaker, the problem is with sending, not receiving.

A repeater with forwarding off does not answer, and neither does an ordinary node. You can ask once a minute.

:: Transmits: yes, one short question

## Check the route {#node.route}

Find a repeater by name or the start of its key and click it on the list, or use “Check the route” next to it in Contacts. The result appears below the list. A packet goes there and returns the same way. You see SNR for every leg and which is weakest. SNR is reported by whoever received it.

:: Transmits: yes, at most once every 30 seconds

### Automatic

You see the **remembered route** at once and where the chat knows it from: the node or a packet heard recently. Showing it transmits nothing. The packet takes exactly this route. When the chat knows no route, it says so, and it can ask a repeater you have the password for.

### Change this route

Moves the remembered route to “I choose”. You can add or remove a repeater there.

### I choose

You arrange the repeaters from your node to the target. With none, the packet goes straight there. **Remove from the route** takes a repeater out.

### Copy the result

Copies the legs and their SNR as text, e.g. to send to the repeater’s keeper.

### The packet did not return

A leg is too weak, a repeater did not pass it on, or another one shares its short key. Try again or use another way.

## Range test {#node.trial}

### Start the test

Sends a few short messages on the chosen channel and counts which repeaters repeated them. Do it before and after changing an antenna, then compare. Not possible on Public.

:: Who sees it: everyone on the chosen channel
:: Transmits: yes, as many times as you set

### Stop

Ends the test. The result so far stays.

## Power and antenna {#node.power}

The slider sets the transmit power on the node. Below, the chat works out the radiated power with your antenna and whether it is within the limit. For that, enter the device, antenna gain and cable below. When the power is too high, the chat says what to set.

## Channels and regions {#node.channels}

Every node has its own channels and its own regions. A change applies to the node chosen at the top.

### Region

A message with a region is passed on only by repeaters that have it set. With a wrong region it may reach nobody. **Region for new channels** applies to those without their own.

### New channel: Public (#)

The key comes from the name, so anyone who knows the name can read it. Lower-case letters, digits and hyphens. “Add” works only when the name is correct.

### New channel: Private (with a key)

Take the key from the MeshCore app of someone who has the channel. It goes straight to the node: the chat does not store it, show it or leave it in Home Assistant’s events. The counter under the field shows how many of the 32 characters are typed and which one is not allowed. The name can have 31 bytes, a letter with an accent takes 2.

### Remove from the node

The channel disappears from this node. If another node has it too, the conversation and account access stay, unless you tick “Also in the other nodes”. When no node has it, accounts lose access to it. The history stays unless you tick “Delete the conversation history too”.

:: Who sees it: it disappears for all accounts
:: Undo: a # channel can be added again. A private one is lost without its key

## Name and position {#node.position}

### Name

Changes the name others see. Entities in Home Assistant keep the old one.

:: Who sees it: the whole network, after the next advert

### Save position, Use the Home Assistant position

The map shows the saved position. Move the marker, type the coordinates or use “Use the Home Assistant position”. Only “Save position” saves the change; until then you see “Unsaved change”. A repeater’s position is set the same way. Distances in the chat depend on it.

### Include the position in adverts

On: everyone in the network sees the node on the map. Off: the position stays on the node and the chat shows no distances, because they could reveal it.

## Advanced {#node.advanced}

Settings that rarely change: the route code (`path.hash.mode`), double confirmations (`multi.acks`), the default region (`default scope`), telemetry and radio parameters (`radio`). The grey name in brackets is the original MeshCore name, the same as in guides.

**Telemetry** says who may ask the node over the radio about its battery, position and sensors. The position reveals where you are.

**Default region of the node** is used for adverts, private messages and channels you set no region for in “Channels and regions”. Once you enter it, repeaters without that region will not pass them on, so enter one that is used in your area.

### Try for 10 minutes and Go back now

Changes the radio parameters only for a while. The node then hears another network, and nothing arrives from the present one, warnings included. After 10 minutes the chat restores the previous parameters by itself, also after a Home Assistant restart. “Go back now” ends the trial early.

### Save for good

Asks twice and has you type the name of the node. You can undo the change in the same place, because Home Assistant does not use the radio to reach the node.

## Setting sets {#node.sets}

Settings saved under your own name, e.g. “Home” and “Mast”. Up to 10 for each device. A set also holds the antenna from the power calculator, and the radio parameters only for viewing. There are no keys, passwords, channels or contacts, so a set does not replace a node backup.

### Compare and Restore

“Compare” shows what is different. “Restore” sends only the differences you leave ticked. Before that it saves the present settings as “Before the change”, so you can always go back.

### More: Rename and Remove

Renaming an entry of the log turns it into an ordinary set, so it stays for good.

### Change log

Who changed what from the chat and when, with the value before and after. Each entry lets you go back to the state before the change. Several changes by one person within 10 minutes make one entry, and the last 10 stay. Passwords and keys are not shown, only that they were changed. The chat does not know about changes made in the app or over a cable.

The log works the same in every network, also for repeaters and remote nodes. It transmits nothing.

## Node backup {#node.copy}

### Remind me about the backup

Turns off the reminder and the red dot next to the tab name and on the tile.

### I made a backup today

Saves the date of the backup you made in the MeshCore app. The chat does not make it. From then on it watches for changes, e.g. a new channel.

## Node monitoring and notifications {#node.missing}

How many minutes to wait before the phone is told the node is not working.

The time counts from the last sign of life. When the node has been silent for over a minute, the chat asks it over your home network whether it works. After two unanswered questions it shows the node as unavailable and does not send messages through it. The MeshCore integration may take many minutes to notice a power cut.

## Network traffic

Describes what the node chosen by its tile hears, not the whole network. It transmits nothing.

### What to show

The whole network or one repeater: how many packets passed through it, who it gets them from and who it passes them to. For your own repeater you also see its counters.

### Is it crowded {#traffic.crowd}

How busy the air is now and on a chart for a day, a week or a month. **Notify when it gets crowded** tells administrators, at most once every 6 hours.

### What takes the air {#traffic.kinds}

How much time channels, adverts, polling and private messages take.

### Rankings {#traffic.ranks}

Who takes the most air time, sends adverts most often, polls most, which channels are busiest and where messages go. A well-placed repeater is often high up, so this is not a list of culprits.

### Live and Pause {#traffic.feed}

The latest packets, without message text. “Pause” stops only the list; statistics keep counting.

### Worth checking {#traffic.check}

Wrong clocks, identical hashes, too frequent adverts, new and silent ones.

### For repeater keepers

In the same section, below the list of things to check. **Copy the report for admins** puts a summary on the clipboard. **Prepare a short message** writes a shorter one into the text field of the chosen conversation, and you send it yourself.

### Two nodes {#traffic.pair}

Visible with several nodes: how much of what this node hears the others hear too.

### Show the traffic map {#traffic.again}

Replays on a map how packets travelled in the chosen hour, up to a day back.

### Range records {#traffic.best}

The five longest ways of a message: today, this month and ever. Each sender has one place on the list, with their best result. Each node has its own records; the switches and the choice of channels are shared. **Clear records** starts this node over and cannot be undone.

# Meshtastic node {#mt} {admin}

It appears in the **Nodes** tab when you add a node from the Meshtastic integration.

## Save to the node and Undo

Changed settings gather on a bar at the bottom of the section and are marked “changed”. They go to the node only after **Save to the node**. The node may restart then, so it is better to change several things at once. **Undo** drops the unsaved changes of this section. **Saved** means the node confirmed.

## Status {#mt.state}

Board, firmware version, battery and how busy the channel is. The radio serves one connection at a time, so the phone app and Home Assistant can get in each other’s way. “TCP proxy” in the Meshtastic integration options helps: the app then connects to Home Assistant instead of the node.

## Nodes in the network {#mt.nodes}

All nodes the radio remembers. In Meshtastic you do not have to add anyone to write to them.

### Add to favourites, Remove from favourites

The radio does not forget favourites when it runs out of space.

### Ignore, Stop ignoring

The radio drops everything that comes from this node.

### Ask for position, Ask for battery

Sends a question to the node. The answer appears in the list if the node is in range and shares it.

:: Transmits: yes

### Manage over the radio

Adds the node as a separate tile. You can then change its settings without connecting to it, for example on a mast. That node must have your node’s key entered: you find it in the Status section of the new tile.

### Read from the node

Asks the remote node for the settings of one section. “Reading” shows the progress. The chat does not ask by itself, so as not to occupy the network.

:: Transmits: yes

### Remove from the radio

The node leaves the list and comes back when the radio hears it again.

## Name and role {#mt.who}

The long name is shown next to messages, the short one, up to 4 characters, on the screens of other nodes. The role decides how eagerly the node repeats messages of others. At home CLIENT is best.

### Licensed operator

Only for people with a radio licence. The name is then a call sign and messages are sent without encryption.

## Channels {#mt.channels}

A channel is a name and a key. To talk, both nodes need both to be the same. There are eight slots; the first channel is the primary one and cannot be removed.

### Change, Add a channel

After a rename the conversation, access and notifications move to the new name. When all slots are taken, remove a channel first.

### Generate a new one

Makes a key nobody else knows. Copy it before saving and enter it on the other node, because the chat does not show it later.

### Position on this channel

Says how precisely others on this channel see your node. On a channel known to everyone choose “do not share” or a few kilometres.

### Remove the channel

Frees the slot together with the key. The conversation stays in the chat unless you tick its deletion.

## Radio {#mt.radio}

The region, preset and frequency slot must be the same as for others, otherwise the nodes do not hear each other. The hop limit says how many times a message may be passed on: 3 is almost always enough and more clogs the network.

### I know, save

It appears when a change may cut the node off from the network or from Home Assistant. The reason is on the bar, in red.

## Position and GPS {#mt.place}

A fixed place is for a node without GPS or one that does not move. How precisely others see it is set separately in each channel.

### Back to GPS

Removes the fixed place from the node.

## Security {#mt.safe}

You can show the public key to anyone: others use it to write to you privately. The chat neither shows nor changes the private key. Back it up in the Meshtastic app.

An admin key is the public key of another node that may change the settings of this one over the radio.

## Connections {#mt.link}

Wi-Fi, cable, Bluetooth and MQTT. Take care with the connection the node uses to reach Home Assistant: once it is off, only the app or a USB cable is left.

### Clear

Removes the saved password from the node. A saved password is not visible; you can only type a new one.

## Screen and power {#mt.screen}

How long the screen stays on and whether the node saves power. A node that saves power sleeps and disappears from Home Assistant.

## Modules {#mt.modules}

Extra firmware functions. Each module has its own page with all settings. Modules missing from the node’s firmware will not turn on.

### Add an item

Another row in the list, for example a pin of the board.

## Check the route in Meshtastic {#mt.route}

Choose a node and press the button. The chat shows who passes the packet on, there and back, with the signal of every leg. The weakest leg is at the bottom. “This node did not report the way back” means older firmware, and a node without a shared key is shown as “?”. “Asking, up to a minute…” means waiting for the answer.

:: Transmits: yes

## Range test in Meshtastic {#mt.trial}

Works as in MeshCore, but the radio only says whether someone repeated the message, without a name or signal. It is not possible on the primary channel without its own key, because everyone reads it.

## Meshtastic setting sets {#mt.sets}

### Save the set

Remembers the present settings under a name. It holds no passwords, keys or channels.

### Compare, Restore

The comparison shows what differs: now on the left, in the set on the right. **Restore** prepares the changes on the bar; they go to the node only after “Save to the node”. Below is the **Change log**: who changed what and when, with the value before and after. It works as for a MeshCore node.

## Maintenance {#mt.service}

### Read the settings again

Useful when someone changed something in the app. Transmits nothing over the radio.

### Stop managing

Removes the tile of the remote node. Nothing changes in the node itself.

### Restart node

The node disappears for some seconds. Nothing is erased.

### Shut the node down

You can turn it on again only with the button on the board or by cutting power.

### Forget known nodes

The node list in the radio starts again. Conversations in the chat stay.

### Factory settings

Erases settings, channels and channel keys. It cannot be undone.

# MeshCom node {#cm} {admin}

You see it in the **Nodes** tab when you add a node from the MeshCom integration. This is an amateur radio network: you need a licence and your own callsign. Nothing is encrypted, not even direct messages.

The MeshCom integration controls transmitting: it has a switch, a list of accounts that may transmit and a limit of one message every 30 seconds. The chat waits for its turn and does not bypass these rules.

## MeshCom state {#cm.state}

Board, firmware, battery and whether the node is connected to the server. MeshCom firmware has an expiry date: the section warns when it is near.

## Stations {#cm.nodes}

Whom the node has heard, how strongly and through whom. To write a direct message, use **+** on the conversation list.

## Callsign and text {#cm.who}

The name, comment and symbol others see on the map. Change the callsign itself on the node's page.

## Groups {#cm.groups}

The node listens to at most six groups. Each is a separate conversation in the chat, and a new one appears right after saving. “Everyone” is always there too.

## MeshCom radio {#cm.radio}

Country and band must be the same as in the rest of the network. Only the board knows the maximum power, so the node refuses too much, and what it refused stays on the bar.

## Gateway {#cm.gate}

Passes messages between the radio and the MeshCom server. The node then also transmits messages from the internet, under your callsign.

## MeshCom position {#cm.place}

Everyone can read the position, also on the map on the internet. **Precision of the sent position** rounds it.

## MeshCom connectivity {#cm.link}

Wi-Fi, addresses and how the node connects to Home Assistant. A wrong change cuts it off, so the chat warns you. The chat does not read the Wi-Fi name and password: enter them only when you want to change them.

## MeshCom security {#cm.safe}

Permission to manage the node from another node, over the radio and with a password. Set the passwords on the node's page, then enter them in the MeshCom integration.

## MeshCom display and power {#cm.screen}

Display, LEDs, button, time zone and power saving.

## MeshCom modules {#cm.modules}

Sensors, anemometer, analogue input, beeper, message store, own telemetry, APRS-IS weather and planned updates. You only see what this node can do.

## MeshCom maintenance {#cm.service}

### Send the position

Transmits the position once, right away.

:: Transmits: yes

## MeshCom sets and log {#cm.sets}

They work as for a Meshtastic node.

## Remote MeshCom node {#cm.far}

Nodes you add for management in the MeshCom integration get a “remote” tile: **Settings → Devices & services → MeshCom**. The chat asks nothing by itself. One “Read from the node” gives all settings, and every change is a separate command, at least 10 seconds. When the node does not answer, the change may have worked, so read it again.

:: Transmits: yes

# Repeaters {#relays} {admin}
> managing, base and map

## My repeaters

Repeaters you manage. Only those you add in the MeshCore integration with “Add Repeater Station”. The password stays there; the chat does not know it.

Red dot next to the tab name: one of them does not answer or waits for a key backup.

### Add a repeater

**+ Add a repeater** next to the tiles leads to the MeshCore integration. There you choose the repeater and enter its password. After you come back to the chat it appears by itself as a tile.

### Hears directly {#relay.near}

Repeaters your repeater hears without help, and how well. The list comes from their adverts, so after a restart or an antenna change it is empty and fills up over a few hours.

**Search for neighbours** fills it at once: the repeater asks who hears it, collects answers for a minute, and the chat reads the list by itself and marks the new ones. Another search is possible after two minutes, because neighbours answer only a few times. Needs firmware 1.14 or newer.

**Remove** next to a name deletes the entry, for example of someone who is gone. It comes back once the repeater hears them again.

:: Transmits: yes

### Power and board {#relay.device}

Where the repeater gets its power, why it last started, at what voltage, which board it is and the bootloader version. “Power came on” usually means it was lost before, while “it froze” is not about the power supply. What the board does not give is not shown.

- **Read sensors:** voltage, board temperature and connected sensors, at once, without waiting for the MeshCore integration.
- **Correct the reading:** enter the battery voltage from a meter and the chat recalculates the multiplier (`adc.multiplier`). Battery protection depends on this reading too. **Back to factory** undoes it.
- **GPS on** and **Take the position from GPS:** only on boards with GPS.
- **Reset counters:** received, sent and time on air start from zero.

:: Transmits: yes

### The repeater has a battery

On by default. Turn it off when the repeater runs only from a power supply, for example on a wired mast. You will see “Supply voltage” instead of “Battery”, the percentage and the reading correction disappear, and the chat will not notify about a low battery. The chat cannot detect this itself, because the repeater gives only the voltage, and a charger without a battery shows about 4.2 V. Set separately for each repeater.

:: Transmits: no

### Turn on update mode

The repeater then waits for new firmware over Bluetooth or Wi-Fi, depending on the board. You upload the file with a phone, standing next to it. Do not use it from afar, because after a failed upload you have to come with a cable. A restart of the repeater turns this mode off.

:: Undo: restart the repeater

### Who has access {#relay.access}

Nodes that logged in with a password, and their rights: administrator, read and write, or read only. **Revoke** removes a node from the list. You cannot remove your own, because the chat would lose the repeater. Whoever knows the password will log in again, so also change the password in the MeshCore app and in the integration.

:: Transmits: yes

### Dots next to sections

Green: fine. Orange: needs a look, for example forwarding is off. Red: does not work. Grey: not known, because the section was not read or the repeater is silent.

### Connect through

Shown with several nodes. Choose the node that talks to the repeater: readings, changes, sets, the clock and watching all go through it. Each one shows its route. The best one is usually the node that hears the repeater directly. A node without a password is greyed out, add the repeater to it in the MeshCore integration.

A repeater added to several nodes has one tile. The latest readings and sets stay after the change, and the charts show the history collected by the chosen node. When the node is not working, the chat says so and offers another one, but never changes it by itself.

:: Transmits: no

### Clear the route

The node remembers which repeaters lead to yours. When you move the repeater, it keeps asking by the old route and gets no answer. After clearing, the next question goes by all routes and the node saves the one that worked.

:: Transmits: no, only the next question does

### Use this route

“The last advert came this way” shows the repeaters that brought your repeater’s advert. The button saves this route in the node, in the reverse order. Radio is often weaker the other way, so if it does not work, clear it with “Clear the route”.

:: Transmits: no, only the next question does

### It works but does not answer

Orange frame: the chat heard an advert of the repeater within the last 12 hours, but questions get no answer. Usually an old route is to blame. The red frame “Not answering since” appears only when there are neither answers nor adverts.

### Read and Read again {#relay.state}

Asks the repeater for its state, neighbours or settings. Each setting is a separate question by radio, so it may take a few minutes. Each section reads only its own settings.

The chat repeats an unanswered question, at most three times in total. If something is still missing, you see what, and **Finish** asks only for that.

:: Transmits: yes

### Name, power and position, and Forwarding and adverts {#relay.basic relay.forward}

Name (`name`), power (`tx`), position (`lat`, `lon`), position in adverts (`advert.loc`), forwarding (`repeat`), adverts (`flood.advert.interval`, `advert.interval`), hop limits (`flood.max`, `flood.max.unscoped`), route hash (`path.hash.mode`) and loop detection (`loop.detect`). After each change the chat reads the value back and only then says “Confirmed”.

- **Adverts:** how often the repeater announces itself to the whole network, and separately to its neighbours.
- **Repeat messages up to hops:** packets that made more jumps are not repeated. “Without region” is a separate limit for messages without a region.

**Forwarding: Turn off** means the repeater helps nobody, though it still answers. **Turn on** brings it back.

:: Transmits: yes

### Advanced repeater settings {#relay.advanced}

Everything that can be changed, except passwords, the private key, erasing the memory and switching off. Each one shows its factory value. What this board does not have is not shown.

- **Transmit time limit** (`dutycycle`)**:** 50% from the factory, while in Europe 10% is allowed on the usual MeshCore frequency. Set 10% before the repeater goes on the mast.
- **More sensitive receiver** (`radio.rxgain`) and **amplifiers on the board** (`radio.fem.rxgain`, `radio.fem.txgain`).
- **Check that the channel is free** (`cad`) and **interference threshold** (`int.thresh`)**:** fewer packet collisions.
- **Reset the gain every** (`agc.reset.interval`)**:** when the repeater goes deaf after a strong signal.
- **Adverts of others: up to hops** (`flood.max.advert`).
- **Delays** (`txdelay`, `direct.txdelay`, `rxdelay`)**:** when several repeaters hear the same, they do not send at once.
- **Double confirmations** (`multi.acks`), **owner information** (`owner.info`), **power saving** (`powersaving`), **home and default region** (`region home`, `region default`).

**Radio parameters** (`radio`) have two buttons. **Try for 10 minutes** changes them for a while: the repeater goes back by itself, after the time or a restart, even without Home Assistant. **Save for good** asks twice, has you type the name and restarts the repeater. You may not be able to undo this over the radio, because a node with other parameters does not hear the repeater.

:: Transmits: yes

### Repeater setting sets {#relay.sets}

They work as for a node. Before saving, the chat reads all sections, and after every change it checks it in the repeater. The power changes last. If the repeater falls silent halfway, you see how much it took and what is missing: **Finish** sends the rest, and **Leave it** ends the restoring.

:: Transmits: yes

### Regions {#relay.regions}

Regions that are on are passed on. “Remove” deletes a region from the repeater, but first remove the ones inside it.

When adding, choose the **parent region**, for example a county inside a country. If you enter a name that already exists, the region moves, and it stays on or off as it was.

### Clock and commands {#relay.clock}

- **Check the clock:** asks for the time and shows the difference.
- **Set clock:** works when the repeater is slow.
- **Repair clock:** when it is fast. Resets the clock, restarts the repeater and sets the time. It is down for about a minute.
- **Watch the clock:** the chat itself sets a clock more than 2 minutes slow, at most once a day. After a restart or a power cut the repeater’s clock usually goes back by years. The chat then sets it right away, at most 6 times a day. When the limit is used up, the section says so. That many restarts usually mean a power problem.

### Monitoring and notifications {#relay.guard}

**Monitor the repeater:** every few hours the chat asks whether the repeater works. If it has heard it recently, it does not ask. An advert is a sign of life too. After three unanswered questions, 10 minutes apart, it notifies the administrators’ phones. Before the alarm it clears the saved route once and asks again, because the repeater may have moved. It also tells you when the repeater is back.

**Check every** sets how often, from 1 to 24 hours. You can monitor other people’s repeaters in **Database and map**. There the chat only listens, so you learn later.

**Notify the phone when** is chosen separately for each repeater:

- **The repeater went quiet or came back:** with a sound also at night. The others have no sound from 22 to 7.
- **Its clock could not be repaired:** when the chat managed by itself, it does not bother you.
- **It restarted:** with the number of restarts in 24 hours. Frequent ones usually mean a power problem.
- **The battery fell below** the chosen voltage.
- **Repeating is off:** checked once a day.

:: Transmits: yes

### Send advert and Advert to neighbours

The first announces the repeater to the whole network, the second only to those who hear it directly.

### Log in again

Use it when the repeater stopped answering. The password comes from the MeshCore integration.

### Restart repeater

Restarts it. For a moment it passes on nobody’s messages.

### I have the key saved {#relay.copy}

Saves the date since when you have a copy of the repeater’s private key. It can be read only over USB, so do it before mounting.

## Database and map

### Search and Sort on the repeater list {#base.list}

Searches by name and the start of the key. Order: heard most recently, heard longest ago, by name or nearest. Those without that information come last.

### Watch and Stop watching {#base.guard}

Tells you when a repeater goes silent for longer than you set, and when it is back. **Set to** sets the time from how often it is really heard.

### Network map {#base.map}

The first section on the list. Repeaters known from the last week. The colour tells how well those heard directly come in. “Show routes from the last hour” draws who passed to whom. “Hide silent” hides those not heard for a day. **Full screen** enlarges the map. On a phone you can drag it in any direction there, and only sideways in the section, so that the page can still scroll.

### Remember heard repeaters

Names in routes come from this base. When off, the chat knows only those the MeshCore integration has now, and asks about the collected ones: “Keep for later” or “Delete collected”.

### Also download from the official map and Download now {#base.names}

Adds names and positions from map.meshcore.io for the chosen area. Downloads about 60 MB. Your home position is sent nowhere.

### Delete the whole base

Deletes remembered names and positions. Names saved with messages stay, and repeaters known to the MeshCore integration return by themselves.

# Settings {#settings} {admin}
> accounts, channels, conversations, history

## Accounts {#settings.accounts}

### Channel access

Tick what the person sees. It works at once.

With several networks the channels are grouped, and the switch next to a network’s name hides all of it, also channels added later. Your ticks stay, so turning it back on restores everything. An administrator sees every network.

### Signature

Text added before messages from this account, e.g. “Anna:”. Without it others do not know who at home is writing.

### Sends through node

Visible with several nodes. An account with a chosen node sends only through it. When that node is down, the message does not go through another.

### Phone for notifications

A phone with the Home Assistant app that gets this account’s messages. Only after a phone is chosen do the switches for what to notify about appear in “My chat” of that account.

### Set what to notify about

Visible at your own account. Opens **Chat → My chat → Notifications and sound**.

### Hide this account on the list

Only tidies this list. Permissions do not change.

## Conversations {#settings.talks}

### Alarm channel and Highlight a message for

Messages from this channel are red at the very top of the list for the chosen number of hours. Everyone can also get a notification from it.

### Sending attempts

How many times to repeat an unconfirmed private message. The last attempt goes all ways. 1 means no repeating.

### Merge repeated messages

The same private message repeated within 30 minutes is shown once, with the number of repeats.

### Small history

For busy channels. They have their own, smaller message limit and are muted at start.

## Sending queue {#settings.queue}

When several messages wait at once, the queue decides which goes first. The rules are the same in every network. Whoever sends a message says where it goes: you in a conversation, an integration in its own settings.

Adverts, commands to repeaters and route checks do not go through the queue.

### Now

What every node is sending and what is waiting: the kind, where to, who sent it and for how many seconds. It is usually empty, because a free node sends at once. “Waiting for a node” shows messages from integrations for which no node works now.

### Withdraw

Removes a message that is still waiting. One that is being sent cannot be taken back. For a retry of a private message it ends the remaining attempts.

### Recently sent

At the bottom of the “Now” frame. The folded row shows the newest message and its result; click it to open the list. The last 50 messages, also after a restart of Home Assistant, without their text. Each shows how long it waited, which repeaters repeated it and what happened to it, and with several nodes also which one sent it:

- **repeated 3×:** your node heard three repeats. Repeaters it cannot hear are not counted. Some networks give no number.
- **delivered:** the recipient of a private message confirmed it.
- **nobody repeated it** or **not confirmed:** it went out, but nobody knows whether anyone received it.
- **not sent:** the reason is next to it.

The “Show more” button opens the whole list.

### Which node

Shown when you have at least two nodes in one network. Messages from integrations and automations and forwarded ones go out through the first node from the top that works and has the channel. One message leaves from one node, so nobody gets it twice. When you write in the chat, you choose the node there.

### Take turns, never transmit together

Nodes of one network use the same frequency, so close to each other they would jam one another. They wait for each other and leave a 3 second pause. A frozen node holds the other for a few seconds at most. Turn it off when they are far apart.

### Who goes first

The higher, the sooner. Change the order with the arrows, also while something waits. Nothing interrupts a transmission in progress, and within one row the older message goes before the newer one.

A row marked “new” was added by an integration. It stands where its author suggests, and you can move it.

### Add to the queue

Automations and other integrations can transmit through the chat too. Each reports first and you decide. Until you add it, it transmits nothing. Alerts for Poland and Network Guard for UniFi join the queue by themselves, because you decide about their messages in their own settings.

Automations do not transmit in MeshCom, because they would use the owner's callsign.

### Change

- **May write on open channels:** Public, channels with # and others that everyone reads. Off at first.
- **At most per hour:** protects the network from an automation stuck in a loop.

The description for authors of integrations and automations is in the repository, in `docs/kolejka.md`.

### Remove from the queue

From now on this integration transmits nothing through the chat. You can add it again.

## Forwarding between networks {#settings.forward}

You see this section when the chat has nodes in at least two networks. At first nothing is forwarded.

### Add forwarding

Choose the channel messages come from and the channel they go to, then turn on **Forward**. The other network sees the sign of the first one and the author, for example “[MC] Ala: hi”: MC is MeshCore, MT Meshtastic, CM MeshCom. A message that is too long ends with an ellipsis.

- A message that already has such a sign goes no further, so nothing goes round in circles, also when someone nearby forwards the same way.
- Private messages, commands for your home, the bot's replies and range tests are never forwarded.
- Only what the **owner of the callsign** writes in the chat from their own account goes to MeshCom. Everything there goes out under that callsign, and authors from other networks have none. A message sent from the radio app does not count, because anyone can enter any name on the radio. From MeshCom to other networks everything goes.
- When a channel with a key would go where everyone can read it, you have to confirm it separately.

Every forwarded message takes up the air of the other network. Do not forward busy public channels, and ask their users first. The hourly limit protects against flooding.

:: Transmits: yes

### Delete the forwarding rule

From now on nothing is forwarded. Messages that went through stay.

## History {#settings.history}

### Keep messages for and Most messages

Older ones are deleted by themselves, only from Home Assistant. Lowering a limit deletes the surplus at once, for good.

### Conversations without a node

Conversations you can no longer write in, because there is no node of that network or no node has that channel. A conversation with your own node, held from another one you disconnected, goes here too. They are not on the chat list or in the search.

- **Open:** shows the conversation, read only.
- **Delete:** removes the whole history of the conversation, and for a channel also the accounts' access and its settings in the chat.

When the node or channel returns, the conversation goes back to the list by itself. A channel removed outside the chat comes here after 10 to 20 minutes. A lost connection to the node alone moves nothing here. Without such conversations the frame is not shown.

:: Who sees it: only the administrator; a deleted one disappears for all accounts
:: Undo: not possible

### Removed nodes and repeaters

Readings, setting sets, backup dates and choices in the chat settings for devices that are no longer here. The chat does not know passwords or keys. When the device returns, the chat uses this data, so leave it for a short break.

**Delete** does not touch conversations, the list of heard repeaters or the device itself. Clear the channels and keys in a node you give away separately.

:: Undo: not possible

## Integration {#settings.integration}

### Settings copy: Restore

Goes back to the settings, accounts and bot rules from before the update. The current ones become a copy, so you can return. Conversation history does not change.

### Integration status and Copy

How much space and work it takes. “Copy” prepares data for a bug report, without names, texts and positions.

## Restore default

Next to a slider it returns to the recommended value shown below it. It affects only that slider.

# Dashboard cards {#cards}
> four cards and their options

**Edit dashboard → Add card** and type “chat”. A card shows only what the account may see.

## Radio chat – full chat

The channel list and conversation, as in the sidebar. You can set the first channel, a return to it after a few idle minutes and the channels where writing is allowed. Good for a wall tablet. Height 0 means to the bottom of the screen.

## Radio chat – new messages

The number of new messages and the latest ones. **When there is nothing new** it can hide. **Where a tap leads:** empty opens the full chat, a chosen dashboard view opens at the right channel.

## Radio chat – conversation

One channel or contact. With **Writing** off it is read-only.

## Radio chat – node and radio

Node state, battery, noise and a chart of repeater signal.

## The card is not on the list

Refresh the page with Ctrl + F5. In the phone app close it and open it again. For a YAML dashboard add the resource `/mesh_radio_chat_karta/karty.js`, type `module`.

# Something wrong? {#trouble}
> common problems

## I see no channels

An administrator must tick channels for you in the chat settings, in Accounts.

## Node disconnected

- Check the node’s power and its Wi-Fi or cable.
- In **Settings → Devices & services → MeshCore** reload the integration.
- The MeshCore app connected to the same node may take over the connection. With firmware 1.19 or newer it can work next to the chat over Bluetooth.

## Nobody repeated my message

No repeater heard it, or the chat did not hear the repeat. Check the channel’s region: a wrong one stops the message at the first repeater. Then the antenna and its place.

## A private message does not arrive

Both people must have each other in their contacts. Send your advert and ask for theirs.

## A route shows a code instead of a name

The chat has not heard that repeater’s advert yet, or the code matches several. Turning on the official map in **Repeaters → Database and map** helps.

## No notifications

- An administrator must assign you a phone in Settings, in Accounts.
- In “My chat” check what is on. Public channels do not notify at start.
- On the phone check that the Home Assistant app may send notifications.

## The repeater does not answer

1. If it has moved, click **Clear the route** and then **Read again**.
2. Click **Log in again** and read once more. With a wrong password the repeater is silent too.
3. It may be out of range or without power. The last advert is shown in the “Not answering since” box.

A wrong repeater clock also blocks commands.

## Terms: hop, SNR, advert, flood

- **Hop:** one jump through a repeater.
- **SNR:** how much stronger the signal is than the noise. Higher is better, and LoRa receives below zero too. The number always stands next to the one who received: “Komin → (4.5 dB) You”. An ordinary packet allows measuring only the last leg, “Check the route” knows them all. Lists and charts say who is hearing.
- **Advert:** a node’s announcement that lets others see it.
- **Flood:** sending all possible ways at once.
