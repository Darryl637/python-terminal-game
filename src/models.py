from pydantic import BaseModel, Field, PrivateAttr
from typing import List, Literal, Union, Callable
from src.constants import NEW_GAME, STATS, ROLLED_STATS
from src.utility import (
    is_non_negative,
    is_valid,
    is_positive,
    generate_id,
    add_stats,
)
from datetime import datetime, time
from src.user_io import UserIO


class HeldItem(BaseModel):
    item_id: str = ""
    durability: int = 500


class Layers(BaseModel):
    first: Union[HeldItem, None] = None
    second: Union[HeldItem, None] = None
    third: Union[HeldItem, None] = None
    forth: Union[HeldItem, None] = None
    fifth: Union[HeldItem, None] = None


class Levels(BaseModel):
    Combat: int = 0
    Pilot: int = 0
    Engineer: int = 0
    Smuggler: int = 0
    Bounty_Hunter: int = 0
    Slicer: int = 0
    Diplomate: int = 0


class Statistics(BaseModel):
    Strength: int = 0
    Dexterity: int = 0
    Wisdom: int = 0
    Intelligence: int = 0
    Constitution: int = 0
    hitroll: int = 0
    damageroll: int = 0
    armor: int = 0
    Hp: int = 0
    exp: int = 0


class Character(Statistics):
    max: Statistics = Statistics()
    min: Levels = Levels()
    name: str = ""
    head: List[
        Layers
    ] = []  # This represents items being worn by each head 1+ head locations

    torso: List[Layers] = []
    waist: List[Layers] = []
    legs: List[Layers] = []
    hands: List[Layers] = []
    feet: List[Layers] = []
    arms: List[Layers] = []


class Campaign(BaseModel):
    characters: List[Character] = []
    name: str = ""
    room_id: str = ""
    transport_id: str = ""
    character_count: int = 1
    flags: dict[str, bool] = {}
    inventory: List[HeldItem] = []
    gold: int = 100
    lastupdate: datetime = datetime.now()
    ticks: int = 0
    # password: str


class ItemBase(BaseModel):
    name: str = ""
    value: int = 0

    async def fill(self, user_io: UserIO):
        await user_io.set_state_with_line(self, "name", "what is the item name")
        await user_io.set_state_with_number(
            self, "value", "how much is it worth", is_non_negative
        )


WearLocation = Literal["head", "torso", "waist", "legs", "hands", "feet", "arms"]
wear_locations = ["head", "torso", "waist", "legs", "hands", "feet", "arms"]


class Combatable(ItemBase, Statistics):
    durability: int = 500

    async def fill(self, user_io: UserIO):
        await super().fill(user_io)
        await user_io.set_state_with_number(
            self, "damageroll", "What is the damageroll", is_valid
        )
        await user_io.set_state_with_number(
            self, "hitroll", "What is the hitroll", is_valid
        )
        await user_io.set_state_with_number(
            self, "durability", "What is the durability", is_positive
        )


class Wearable(Combatable):
    wear_location: WearLocation = "torso"

    async def fill(self, user_io: UserIO):
        await super().fill(user_io)
        await user_io.set_state_with_choice(
            self, "wear_location", "Where is it worn", wear_locations
        )


LayerLocation = Literal["first", "second", "third", "forth", "fifth"]
layer_locations = ["first", "second", "third", "forth", "fifth"]


class Armor(Wearable):
    type: Literal["Armor"] = "Armor"

    layer_loc: LayerLocation = "first"

    async def fill(self, user_io: UserIO):
        await super().fill(user_io)
        await user_io.set_state_with_choice(
            self, "layer_loc", "what is the layer location", layer_locations
        )
        await user_io.set_state_with_number(
            self, "armor", "what is armor stat", is_non_negative
        )


class Weapon(Combatable):
    type: Literal["Weapon"] = "Weapon"

    async def fill(self, user_io: UserIO):
        await super().fill(user_io)


Item = Union[Armor, Weapon]
ItemType = Union[Literal["weapon"], Literal["armor"]]


class GoToRoomAction(BaseModel):
    action: Literal["gotoroom"] = "gotoroom"
    room_id: str


Action = GoToRoomAction


class Room(BaseModel):
    areatype: str = ""
    name: str = ""
    desc: str = ""
    actions: dict[str, Action] = {}
    items: List[HeldItem] = []
    hpgain: int = 0
    hptime: int = 0


CLONING_TUBE_ID = "vnum0"

ROOMS = {
    CLONING_TUBE_ID: Room(
        name="Cloning tube",
        desc="You are in a cloning tube\n",
        actions={},
    ),
}


class MobLocation(BaseModel):
    # is_visible: Callable[[Campaign], bool]
    room_id: str


def is_visible(state: Campaign):
    return True


class MobConversation(BaseModel):
    text: str = ""
    item_ids: list[str] = []
    set_flags: dict[str, bool] = {}
    visible_flags: dict[str, bool] = {}  # {"flag visible": False}

    async def fill(self, user_io: UserIO):
        await user_io.set_state_with_line(self, "text", "what do you want them to say")
        await user_io.set_state_with_list(
            self, "item_ids", "what items ids should they have"
        )
        await user_io.set_state_with_dict(
            self, "set_flags", "what flag should update after conversation"
        )
        await user_io.set_state_with_dict(
            self, "visible_flags", "what flag are needed to have conversation"
        )


class BasicMob(BaseModel):
    name: str
    locations: List[MobLocation] = []
    conversations: List[MobConversation] = []
    stock: List[str] = []

    @property
    def is_shop(self):
        return self.stock


def mob_location_room(room_id: str):
    def inner(campaign: Campaign):
        return campaign.room_id == room_id

    return inner


class TransportRoom(BaseModel):
    landing_room_id: str
    ticks_parked: int
    ticks_until_next_room: int


class Transport(BaseModel):
    id: str
    name: str
    room_index: int
    is_docked: bool
    ticks_remaining: int
    rooms: List[TransportRoom] = []


class State(BaseModel):
    transports: List[Transport] = []
    campaigns: List[Campaign] = []
    areas: dict[str, int] = {}
    rooms: dict[str, Room] = (
        ROOMS  # "Room" the quotes are saying to wait until file is loaded
    )
    campaign_index: int = -1
    items: dict[str, Item] = {"stuff": Weapon(name="sheild")}
    # makemob <name>
    # makemob addlocation <mobname> <room_id>
    # makemob <name> add_conversation
    mobs: List[BasicMob] = [
        BasicMob(
            name="droid",
            locations=[MobLocation(room_id="vnum0")],
            conversations=[
                MobConversation(
                    text="have you seen these jedi",
                    item_ids=["stuff"],
                    visible_flags={"got_item": False},
                    set_flags={"got_item": True},
                ),
                MobConversation(
                    text="Move along I'm busy",
                ),
            ],
        ),
        BasicMob(
            name="store", locations=[MobLocation(room_id="vnum0")], stock=["stuff"]
        ),
    ]

    @property
    def room(self) -> Room:
        room = self.rooms[self.campaign.room_id]
        return room

    @property
    def campaign(self):
        return self.campaigns[self.campaign_index]

    @property
    def characters(self):
        return self.campaign.characters

    def buy(self, target: str):
        campaign = self.campaign

        for mob in self.mobs:
            for location in mob.locations:
                if location.room_id == campaign.room_id:
                    if mob.is_shop:
                        for item_id in mob.stock:
                            item = self.get_item_by_id(item_id)
                            cost = item.value
                            currgold = campaign.gold
                            if target == item.name and cost <= currgold:
                                campaign.gold = currgold - cost
                                held_item = HeldItem(
                                    item_id=item_id, durability=item.durability
                                )
                                campaign.inventory.append(held_item)
                                return True
        return False

    def sell(self, target: str):
        campaign = self.campaign

        for mob in self.mobs:
            for location in mob.locations:
                if location.room_id == campaign.room_id:
                    if mob.is_shop:
                        for held_item in campaign.inventory:
                            item = self.get_item_by_id(held_item.item_id)
                            cost = item.value
                            currgold = campaign.gold
                            if target == item.name:
                                campaign.gold = currgold + int(cost * 0.5)
                                campaign.inventory.remove(held_item)
                                return True
        return False

    def hp_change(self, ticks):
        self.campaign.ticks += ticks
        if self.campaign.ticks >= self.room.hptime:
            for character in self.campaign.characters:
                character.Hp += self.room.hpgain
                character.Hp = max(0, min(character.max.Hp, character.Hp))
            self.campaign.ticks = 0
            if self.room.hpgain > 0:
                return "You are healed"
            if self.room.hpgain < 0:
                return "You are damaged"

    def show_inline_stats(self):
        output = []
        for character in self.characters:
            output.append(f"{character.name}: {character.Hp}/{character.max.Hp}")
        return ", ".join(output)

    def get_item_by_id(self, id: str):
        return self.items[id]

    def get(self, item_input: str):
        for index, held_item in enumerate(self.room.items):
            item = self.get_item_by_id(held_item.item_id)
            if item_input in item.name:
                self.campaign.inventory.append(held_item)
                self.room.items.pop(index)
                return True
        return False

    def drop(self, item_input):
        for index, held_item in enumerate(self.campaign.inventory):
            item = self.get_item_by_id(held_item.item_id)
            if item_input == item.name.lower():
                self.room.items.append(held_item)
                self.campaign.inventory.pop(index)

                return True
        return False

    def add_item_to_item_repository(
        # dont format
        self,
        item: Item,
    ):

        item_id = generate_id()
        self.items[item_id] = item
        return (
            item_id,
            item,
        )  # update test for make to work with key and value being returned. check that the item is at that key in dict not just within dict

    def make_mob(self, name):
        self.mobs.append(BasicMob(name=name))

    def make_mob_location(self, name, room_id):
        for mob in self.mobs:
            if mob.name == name:
                mob.locations.append(MobLocation(room_id=room_id))

    def make_mob_conversation(self, name, mob_conversation):
        for mob in self.mobs:
            if mob.name == name:
                mob.conversations.append(mob_conversation)

    def say(self, target: str):
        for mob in self.mobs:
            if mob.name == target:
                for location in mob.locations:
                    if location.room_id == self.campaign.room_id:
                        for conversation in mob.conversations:
                            if self._can_have_conversation(conversation):
                                return self._have_convsation(conversation)
                return "They have nothing to say"

    def _can_have_conversation(self, conversation):
        # detect if flag is set to override conversation
        for key, value in conversation.visible_flags.items():
            if self.campaign.flags.get(key, False) != value:
                return False
        return True

    def _have_convsation(self, conversation):
        # the [key] is the key value updating the value of the key
        for key, value in conversation.set_flags.items():
            self.campaign.flags[key] = value
        for item_id in conversation.item_ids:
            self.campaign.inventory.append(HeldItem(item_id=item_id))
        return conversation.text

    def calculate_score(self, character: Character):
        stats: dict[str, int] = {}
        add_stats(stats, character)
        for wear_location in wear_locations:
            for layer in getattr(character, wear_location):
                for layer_location in layer_locations:
                    held_item = getattr(layer, layer_location)
                    if held_item:
                        item = self.items[held_item.item_id]
                        if item:
                            add_stats(stats, item)
        return stats

    def get_score(self):

        output = []
        for index, character in enumerate(self.characters):
            if index:
                output.append("")
            output.append(f"-= Score for {character.name} =-")
            calculated_score = self.calculate_score(character)
            for stat in STATS:
                original_score = getattr(character, stat)
                output.append(f"{stat[0:3]}: {original_score}|{calculated_score[stat]}")
            # for level in Levels:
            #     print(level)
        return "\n".join(output)

    def search_rooms(self, search):
        filtered = [
            (room_id, room)
            for (room_id, room) in self.rooms.items()
            if search in room.name
        ]
        return "\n".join([f"{room.name}: {room_id}" for room_id, room in filtered])

    def make_exit(self, direction, room_id):
        self.room.actions[direction] = GoToRoomAction(room_id=room_id)

    def delete_room(self, room_id: str):
        del self.rooms[room_id]
        for room in self.rooms.values():
            for action_key, action_value in dict(room.actions).items():
                if action_value.room_id == room_id:
                    del room.actions[action_key]

    def set_room_name(self, room_name: str):
        self.room.name = room_name

    def generate_id(self, areatype: str):
        if areatype not in self.areas:
            startingvalue = len(self.areas) * 10000
            self.areas[areatype] = startingvalue

        else:
            currvalue = self.areas[areatype]
            self.areas[areatype] = currvalue + 1
        return "Vnum" + str(self.areas[areatype])

    def make_room(
        self, room_name: str, todirection: str, fromdirection: str, areatype: str
    ):
        room_id = self.generate_id(areatype)
        room = Room(name=room_name, desc="", actions={}, areatype=areatype)
        self.room.actions[todirection] = GoToRoomAction(room_id=room_id)
        room.actions[fromdirection] = GoToRoomAction(room_id=self.campaign.room_id)
        self.rooms[room_id] = room
        return room_id, room

    def go_direction(self, direction: str) -> bool:
        match self.room.actions.get(direction):
            case a if isinstance(a, GoToRoomAction):
                room_id = a.room_id

                self.campaign.room_id = room_id
                self.campaign.ticks = 0
                return True
        return False

    def spawn(self, item_id, item):
        held_item = HeldItem()
        held_item.item_id = item_id
        held_item.durability = item.durability
        self.room.items.append(held_item)

    async def choose_campaign(self, user_io: UserIO):
        campaigns = self.campaigns or []
        options = ["New Game"]
        for campaign in campaigns:
            options.append(campaign.name)
        option = await user_io.get_choice("Choose your campaign: ", options, True)
        if option == NEW_GAME:
            campaign = Campaign(name="Campaign " + str(len(options)))
            campaigns.append(campaign)
            self.campaigns = campaigns
            # self.save_state()
            self.campaign_index = len(campaigns) - 1
        else:
            self.campaign_index = option - 1
        self.campaign.room_id = self.campaign.room_id or CLONING_TUBE_ID

    def show_equipment(self):
        output = []
        for index, character in enumerate(self.characters):
            if index:
                output.append("")
            output.append(f"Name: {character.name.upper()}")
            output.append("")
            for location in wear_locations:
                layers = getattr(character, location)
                if layers:
                    for layer_index, layer in enumerate(layers):
                        if len(layers) > 1:
                            output.append(f"{location} {layer_index + 1}:")
                        else:
                            output.append(f"{location}:")
                        for layer_location in layer_locations:
                            held_item = getattr(layer, layer_location)
                            if held_item:
                                item = self.items[held_item.item_id]
                                if item:
                                    output.append(
                                        f"\t{layer_location}: {item.name} ({held_item.durability} / {item.durability})"
                                    )

        return "\n".join(output)

    def update_transports(self, ticks):
        messages = []
        for transport in self.transports:
            transport.ticks_remaining -= ticks
            if transport.ticks_remaining <= 0:
                if transport.is_docked:
                    transport_room = transport.rooms[transport.room_index]
                    transport.is_docked = False
                    transport.ticks_remaining = transport_room.ticks_until_next_room
                    if self.campaign.transport_id == transport.id:
                        messages.append("Launching")
                    elif (
                        self.campaign.room_id == transport_room.landing_room_id
                        and not self.campaign.transport_id
                    ):
                        messages.append(f"{transport.name} just left")
                else:
                    transport.room_index = (transport.room_index + 1) % len(
                        transport.rooms
                    )
                    transport_room = transport.rooms[transport.room_index]
                    transport.is_docked = True
                    transport.ticks_remaining = transport_room.ticks_parked
                    if self.campaign.transport_id == transport.id:
                        messages.append("Landing")
                    elif (
                        self.campaign.room_id == transport_room.landing_room_id
                        and not self.campaign.transport_id
                    ):
                        messages.append(f"{transport.name} just arrived")
        return "\n".join(messages)
