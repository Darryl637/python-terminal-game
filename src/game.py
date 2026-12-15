import asyncio

import hmr  # type: ignore[import-untyped]
from colorama import Fore

from src.commands import DO_NOT_PRINT, QUIT, run_command
from src.constants import ROLLED_STATS
from src.models import (
    Action,
    Character,
    GoToRoomAction,
    State,
)
from src.user_io import UserIO
from src.utility import get_index

run_command = hmr.reload(run_command)


class Game:
    state: State
    user_io: UserIO

    def __init__(self, user_io: UserIO, filename: str = "state.json"):
        # add variable to contructor to controll filename default to state.json in test use instance passing in test.json
        self.filename = filename
        self.load_state()
        self.user_io = user_io

    def get_room_name(self, action: Action) -> str:

        rooms = self.state.rooms

        if isinstance(action, GoToRoomAction):
            room_id = action.room_id
            return rooms[room_id].name
        return ""

    is_running = True

    # make rooms save to json upon making room
    async def start(self):
        await self.state.choose_campaign(self.user_io)  # -> magic -> function
        self.save_state()
        # await self.user_io.set_state_with_number(
        #     self.state.campaign,
        #     "character_count",
        #     "How many characters are in your campaign? (1-4)",
        #     validate_campaign_player_count,
        #     skip_if_has_value=True,
        # )
        # self.save_state()
        characters = self.state.campaign.characters or []
        self.state.campaign.characters = characters
        for i in range(self.state.campaign.character_count):
            character = get_index(characters, i, Character())
            if i >= len(characters):
                characters.append(character)
                await self.pick_stats(character)
        needsprompt = True
        asyncio.create_task(self.background_task())
        while True:
            room_id = self.state.campaign.room_id
            room = self.state.rooms[room_id]
            actions = self.get_actions()
            if self.state.campaign.transport_id and needsprompt:
                print("shuttle inside")
                needsprompt = False
            if needsprompt:
                #            os.system("cls")
                self.user_io.print(
                    f"({room.name}) \n--------------------------------------------------------------------------------{Fore.RESET} "
                )
                self.user_io.print(
                    f"{room.desc} \n--------------------------------------------------------------------------------"
                )

                self.user_io.print("Obvious exits: \n" + "\n".join(actions))

                self.user_io.print(
                    "--------------------------------------------------------------------------------"
                )
                for mob in self.state.mobs:
                    for location in mob.locations:
                        if location.room_id == room_id:
                            self.user_io.print(f"{mob.name} is in the room")
                            break

                for held_item in room.items:
                    item = self.state.get_item_by_id(held_item.item_id)
                    self.user_io.print(Fore.GREEN + item.name)
                self.user_io.print(
                    f"\n<Hp:{self.state.campaign.characters[0].Hp}/{self.state.campaign.characters[0].max.Hp}>-<Cr:{self.state.campaign.gold}>"
                )
            needsprompt = True

            line = await self.user_io.get_line(">")
            result = await run_command(self.state, line, self.user_io)
            if result == DO_NOT_PRINT:
                needsprompt = False
            if result == QUIT:
                break

            self.save_state()
        self.is_running = False

    async def background_task(self):
        while self.is_running:
            await asyncio.sleep(1)
            message = self.state.hp_change(1)
            if message:
                self.user_io.print(message)
                self.user_io.print(self.state.show_inline_stats())
            message = self.state.update_transports(1)
            if message:
                self.user_io.print(message)
                self.save_state()

    def get_actions(self) -> list[str]:
        actions = []
        roomid = self.state.campaign.room_id
        room = self.state.rooms[roomid]
        for key, value in room.actions.items():
            room_name = self.get_room_name(value)
            actions.append(f"{key} - {room_name}")
        return actions

    async def pick_stats(self, character: Character):
        # When using self here does it mean the names in characters is the instance
        await self.user_io.set_state_with_line(
            character, "name", "What is your characters name?", True
        )
        self.save_state()
        character_name = character.name
        stat_pool = 575
        for stat in ROLLED_STATS:
            already_allocated_stat = getattr(character.max, stat) or 0
            stat_pool = stat_pool - already_allocated_stat

        def validate_stat(stat: int):
            return 0 <= stat <= stat_pool

        if stat_pool > 0:
            self.user_io.print(f"Pick stats for {character_name}")
            while stat_pool > 0:
                for stat in ROLLED_STATS:
                    value = await self.user_io.get_number(
                        f"Pick your {stat} ({stat_pool} remaining points)",
                        validate_stat,
                    )
                    already_allocated_stat = getattr(character, stat) or 0
                    stat_pool = stat_pool - value
                    setattr(character, stat, value + already_allocated_stat)
                    setattr(character.max, stat, value + already_allocated_stat)
                    self.save_state()

    def save_state(self):
        contents = self.state.model_dump_json(indent=2)
        with open(self.filename, "w") as f:
            f.write(contents)

    def load_state(self):
        try:
            with open(self.filename, "r") as f:
                contents = f.read()
                self.state = State.model_validate_json(contents)
        except FileNotFoundError:
            self.state = State()
