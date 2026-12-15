from src.utility import (
    get_index,
    is_valid,
    generate_id,
    validate_campaign_player_count,
)
from src.user_io import UserIO
from src.user_io import ConsoleUserIO
from src.user_io import TestUserIO
from src.models import (
    State,
    CLONING_TUBE_ID,
    Room,
    GoToRoomAction,
    Campaign,
    ItemBase,
    Character,
    Layers,
    HeldItem,
    Armor,
    Combatable,
    MobConversation,
    BasicMob,
    MobLocation,
    Statistics,
)
from unittest import mock
import pytest
import asyncio
from src.game import Game
import os

TEST_DIRECTION = "north"
OTHER_ROOM_ID = "other room"
ITEM_ID = "abc123"


@pytest.fixture
def dummy_state():
    state = State()
    item_id = ITEM_ID
    held_item = HeldItem(item_id=item_id, durability=100)  # these ids are related
    state.rooms[CLONING_TUBE_ID] = Room(
        name="Cloning tube",
        desc="You are in a cloning tube\n",
        actions={TEST_DIRECTION: GoToRoomAction(room_id=OTHER_ROOM_ID)},
        items=[held_item],
    )

    state.rooms[OTHER_ROOM_ID] = Room(
        name="other room",
        desc="a description",
        actions={TEST_DIRECTION: GoToRoomAction(room_id=CLONING_TUBE_ID)},
    )

    layers = Layers(first=held_item, third=held_item)
    item = Combatable(name="helmet", durability=200, Strength=4, value=15)
    state.items[item_id] = item  # these ids are related
    character = Character(
        Strength=1,
        Dexterity=2,
        Wisdom=3,
        Intelligence=4,
        Constitution=5,
        hitroll=6,
        damroll=7,
        armor=8,
        name="testname",
        torso=[layers, layers],
        head=[layers, layers],
        feet=[layers],
        Hp=500,
        max=Statistics(Hp=500),
    )

    state.campaigns.append(
        Campaign(
            room_id=CLONING_TUBE_ID,
            characters=[character, character],
            gold=20,
            inventory=[],
        )
    )
    mob = BasicMob(
        name="store", stock=[ITEM_ID], locations=[MobLocation(room_id="vnum0")]
    )
    state.mobs.append(mob)
    return state


# should be able to type input user wants in array, NEW GAME start game add into array keep adding what you would be typing to get a game started, final string quit string to quit the game
# this is to make a campaign character set stats and all functions involving starting new game and quiting with updating as expected for new game creation.
async def test_game():
    testuserio = TestUserIO(
        ["1", "testname", "15", "15", "15", "15", "15", "500", "quit"]
    )
    game = Game(testuserio, "test.json")
    await game.start()
    os.remove("test.json")


def test_generate_id():
    id1 = generate_id()
    id2 = generate_id()
    assert id1 != id2


@pytest.mark.parametrize(
    "number_of_players, is_valid",
    [(-1, False), (0, False), (1, True), (2, True), (3, True), (4, True), (5, False)],
)
def test_validate_campaign_player_count(number_of_players, is_valid):
    output = validate_campaign_player_count(number_of_players)
    assert output == is_valid


def test__hp_change(dummy_state):
    dummy_state.hp_change(1)
    assert dummy_state.campaign.characters[0].Hp == 500


def test__get_index__index_in_range():
    list = [10, 20, 30]
    index = 1
    default = 5
    output = get_index(list, index, default)
    assert output == 20, "Valid Index"


def test__get_index__negative_index():
    list = [10, 20, 30]
    index = -1
    default = 5
    with pytest.raises(IndexError):
        get_index(list, index, default)


def test__get_index__index_out_of_range():
    list = [10, 20, 30]
    index = 8
    default = 5
    output = get_index(list, index, default)
    assert output == 5, "Invalid Index"


async def test__get_number__gets_a_number_first_try():
    console_user_io = ConsoleUserIO()
    with mock.patch("builtins.input", return_value="7"):
        prompt = "Is working"
        output = await console_user_io.get_number(prompt)
        assert output == 7


async def test__get_number__validates_number():
    console_user_io = ConsoleUserIO()
    with mock.patch("builtins.input", side_effect=["7", "NAN", "5"]):
        prompt = "Is working"

        def validator(number):
            return number <= 5

        output = await console_user_io.get_number(prompt, validator)
        assert output == 5


@mock.patch("builtins.input", side_effect=KeyboardInterrupt())
@mock.patch("builtins.exit")
async def test__get_number__exits_program(mock_exit, mock_input):
    console_user_io = ConsoleUserIO()
    await console_user_io.get_number("exit prompt")
    mock_exit.assert_called_once_with(0)


class Dummy:
    def __init__(self):
        self.zaboomafom = 4


async def test__set_state_with_line__has_value_skip():
    console_user_io = ConsoleUserIO()
    d = Dummy()
    await console_user_io.set_state_with_line(
        d, "zaboomafom", "testwords", skip_if_has_value=True
    )
    assert d.zaboomafom == 4


@pytest.mark.asyncio
async def test__set_state_with_line__stores_line():
    console_user_io = ConsoleUserIO()
    user_input = "stringtopass"
    with mock.patch("builtins.input", side_effect=[user_input]):
        path = "zaboomafom"
        prompt = "testingwords"
        skip_if_has_value = False
        d = Dummy()
        await console_user_io.set_state_with_line(d, path, prompt, skip_if_has_value)
        assert d.zaboomafom == user_input


async def test__mob_conversation_fill():
    console_user_io = ConsoleUserIO()
    text = "Testing conversation"
    item_id = "conversation id"
    set_flags = {"healing": True}
    visible_flags = {"flag visible": False}
    conversation = MobConversation()
    with mock.patch(
        "builtins.input",
        side_effect=[
            text,
            item_id,
            "",
            "healing",
            "on",
            "",
            "flag visible",
            "noton",
            "",  #
        ],
    ):
        await conversation.fill(console_user_io)
        assert conversation.text == text
        assert conversation.item_ids == [item_id]
        assert conversation.set_flags == set_flags
        assert conversation.visible_flags == visible_flags


# Itembase
# Combatable inherit
# Wearable inherit
# Armor inherit


@pytest.mark.asyncio
async def test__armor_fill__name():
    console_user_io = ConsoleUserIO()
    user_input = "namecheck"
    price = 5
    damageroll = 1
    hitroll = 1
    durability = 500
    wear_location = 1
    type = "Armor"
    armor = 0
    layer_loc = 1
    item = Armor()
    with mock.patch(
        "builtins.input",
        side_effect=[
            user_input,
            price,
            damageroll,
            hitroll,
            durability,
            wear_location,
            type,
            layer_loc,
            armor,
        ],
    ):
        await item.fill(console_user_io)
        assert item.name == user_input
        assert item.value == price
        assert item.damageroll == damageroll
        assert item.hitroll == hitroll
        assert item.durability == durability
        assert item.wear_location == "head"
        assert item.type == type
        assert item.layer_loc == "first"
        assert item.armor == armor


@pytest.mark.asyncio
async def test__set_state_with_number__it_skips():
    console_user_io = ConsoleUserIO()
    d = Dummy()
    path = "zaboomafom"
    prompt = "testingwords"
    skip_if_has_value = True
    with mock.patch("builtins.input") as mock_input:
        await console_user_io.set_state_with_number(
            d, path, prompt, is_valid, skip_if_has_value
        )
        mock_input.assert_not_called()
    assert d.zaboomafom == 4


@pytest.mark.asyncio
async def test__set_state_with_number__stores_number():
    console_user_io = ConsoleUserIO()
    user_input = "3"
    path = "zaboomafom"
    d = Dummy()
    path = "zaboomafom"

    with mock.patch("builtins.input", side_effect=[user_input]):
        prompt = "testingwords"
        skip_if_has_value = False
        await console_user_io.set_state_with_number(
            d, path, prompt, is_valid, skip_if_has_value
        )
        assert d.zaboomafom == int(user_input)


def test__go_direction__has_room__it_can_go(dummy_state):

    assert dummy_state.go_direction(TEST_DIRECTION)


def test__go_direction__does_not_have_room__it_cant_go(dummy_state):
    assert not dummy_state.go_direction("south")


def test__make_room__add_a_room__it_works(dummy_state):
    room_name = "testroom"
    to_direction = "up"
    from_direction = "down"
    areatype = "Coruscant"
    dummy_state.make_room(room_name, to_direction, from_direction, areatype)
    action = dummy_state.room.actions[to_direction]
    assert isinstance(action, GoToRoomAction)
    other_room = dummy_state.rooms[action.room_id]
    other_action = other_room.actions[from_direction]
    assert isinstance(other_action, GoToRoomAction)
    assert (
        other_action.room_id == dummy_state.campaign.room_id
    )  # this checks to make sure new room connects to current room


def test__state__set_room_name(dummy_state):
    room_name = "hallway"
    dummy_state.set_room_name(room_name)
    assert dummy_state.room.name == room_name


def test__state__delete_room(dummy_state):
    assert OTHER_ROOM_ID in dummy_state.rooms
    assert len(dummy_state.rooms[CLONING_TUBE_ID].actions) == 1
    dummy_state.delete_room(OTHER_ROOM_ID)
    assert OTHER_ROOM_ID not in dummy_state.rooms
    assert len(dummy_state.rooms[CLONING_TUBE_ID].actions) == 0


def test__state__spawn(dummy_state):
    dummy_state.room.items == []
    item = dummy_state.items[ITEM_ID]
    dummy_state.spawn(ITEM_ID, item)
    dummy_state.room.items == [HeldItem(item_id=ITEM_ID, durability=item.durability)]


def test__state__get__drop(dummy_state):
    assert len(dummy_state.room.items) == 1
    assert len(dummy_state.campaign.inventory) == 0
    assert dummy_state.get("helmet") is True
    assert dummy_state.get("helmet") is False
    assert len(dummy_state.room.items) == 0
    assert len(dummy_state.campaign.inventory) == 1
    assert dummy_state.drop("helmet") is True
    assert dummy_state.drop("helmet") is False
    assert len(dummy_state.room.items) == 1
    assert len(dummy_state.campaign.inventory) == 0


def test__state__get_score(dummy_state):
    print(dummy_state.campaigns[0].characters[0].max.Hp)
    score = dummy_state.get_score()
    print(dummy_state.campaigns[0].characters[0].max.Hp)
    assert score == "\n".join(
        [
            "-= Score for testname =-",
            "Str: 1|41",
            "Dex: 2|2",
            "Wis: 3|3",
            "Int: 4|4",
            "Con: 5|5",
            "Hp: 500|500",
            "dam: 0|0",
            "hit: 6|6",
            "arm: 8|8",
            "",
            "-= Score for testname =-",
            "Str: 1|41",
            "Dex: 2|2",
            "Wis: 3|3",
            "Int: 4|4",
            "Con: 5|5",
            "Hp: 500|500",
            "dam: 0|0",
            "hit: 6|6",
            "arm: 8|8",
        ]
    )


def test__state__buy(dummy_state):
    name = "helmet"
    item_count = len(dummy_state.campaign.inventory)
    assert dummy_state.campaign.gold == 20
    assert dummy_state.buy(name) is True
    assert len(dummy_state.campaign.inventory) == item_count + 1
    assert dummy_state.campaign.gold == 5
    assert dummy_state.buy(name) is False
    assert len(dummy_state.campaign.inventory) == item_count + 1
    assert dummy_state.campaign.gold == 5
    assert dummy_state.sell(name) is True
    assert len(dummy_state.campaign.inventory) == item_count
    assert dummy_state.campaign.gold == 12
    assert dummy_state.sell(name) is False
    assert len(dummy_state.campaign.inventory) == item_count
    assert dummy_state.campaign.gold == 12


def test__state__say(dummy_state):
    assert dummy_state.campaign.inventory == []
    assert dummy_state.say("droid") == "have you seen these jedi"
    assert dummy_state.campaign.inventory == [HeldItem(item_id="stuff", durability=500)]
    assert dummy_state.say("droid") == "Move along I'm busy"
    assert dummy_state.campaign.inventory == [HeldItem(item_id="stuff", durability=500)]
    assert dummy_state.say("store") == "They have nothing to say"


def test__state__make__makes_an_armor(dummy_state):
    (item_id, item) = dummy_state.add_item_to_item_repository("armor")
    assert dummy_state.items[item_id] == item


def test__state__make__makes_an_weapon(dummy_state):
    (item_id, item) = dummy_state.add_item_to_item_repository("weapon")
    assert dummy_state.items[item_id] == item


def test__state__show_equipment(dummy_state):
    equipment = dummy_state.show_equipment()
    assert (
        equipment
        == """Name: TESTNAME

head 1:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)
head 2:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)
torso 1:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)
torso 2:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)
feet:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)

Name: TESTNAME

head 1:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)
head 2:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)
torso 1:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)
torso 2:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)
feet:
\tfirst: helmet (100 / 200)
\tthird: helmet (100 / 200)"""
    )
