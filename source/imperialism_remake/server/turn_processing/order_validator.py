# Imperialism remake
# Copyright (c) 2026 The Imperialism Remake team
#
# this program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# this program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>

"""
Checks the orders of a client against the state of the server and the game rules.
"""

import logging

from imperialism_remake.domain.enums import WorkforceAction
from imperialism_remake.domain.orders import TurnPlanned
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.workers.workforce_factory import WorkforceFactory
from imperialism_remake.domain.workforce import Workforce
from imperialism_remake.server.turn_processing import nation_view

logger: logging.Logger = logging.getLogger(__name__)

#: actions on a target tile, they depend on the map and the other workers
_TARGET_ACTIONS = (WorkforceAction.MOVE, WorkforceAction.DUTY_ACTION)
#: actions of a worker that stays on its tile
_STATIONARY_ACTIONS = (WorkforceAction.STAND, WorkforceAction.SLEEP, WorkforceAction.DONE, WorkforceAction.DISBAND)


def validate_orders(server_scenario: Scenario, turn_planned: TurnPlanned) -> TurnPlanned:
    """
    Return the orders that are allowed. Workers with refused orders stand still.

    Args:
        server_scenario: The scenario of the running game, it is not changed.
        turn_planned: The orders of a client, for the nation the server assigned to it.

    Returns:
        The allowed orders, without those of workers the nation does not have. Type and position of the workers are
        those of the server.
    """
    nation = turn_planned.get_nation()
    validated = TurnPlanned(nation)
    for order in turn_planned.get_workforces().values():
        workforce = _create_workforce(server_scenario, nation, order)
        if workforce is not None:
            validated.add_workforce(workforce)

    # decide on what the nation can see, like the client does: refusing must neither differ nor reveal hidden resources
    nation_scenario = Scenario(nation_view.get_scenario_base_for_nation(server_scenario, nation))

    # a worker that has to stay can block the target of another one, so repeat until all remaining orders are allowed
    refused = True
    while refused:
        refused = False
        for workforce in validated.get_workforces().values():
            if workforce.get_action() not in _TARGET_ACTIONS:
                continue
            worker = WorkforceFactory.create_new_workforce(nation_scenario, validated, workforce)
            if not worker.is_action_allowed(*workforce.get_new_position(), workforce.get_action()):
                _log_refused(nation, workforce)
                workforce.cancel_action()
                refused = True
    return validated


def _create_workforce(server_scenario: Scenario, nation, order: Workforce) -> Workforce | None:
    """
    Create the worker of an order from the state of the server, with the ordered action.

    Args:
        server_scenario: The scenario of the running game.
        nation: The nation that gave the order.
        order: The worker as sent by the client.

    Returns:
        The worker, None if the nation does not have it.
    """
    known = server_scenario.get_nation_asset(nation).get_workforces().get(order.get_id())
    if known is None:
        _log_refused(nation, order)
        return None

    position = known.get_current_position()
    workforce = Workforce(known.get_id(), *position, nation, known.get_type())
    action = order.get_action()
    if action in _TARGET_ACTIONS or (action in _STATIONARY_ACTIONS and order.get_new_position() == position):
        workforce.plan_action(*order.get_new_position(), action)
    else:
        _log_refused(nation, order)
    return workforce


def _log_refused(nation, workforce: Workforce) -> None:
    """
    Log a refused order.

    Args:
        nation: The nation that gave the order.
        workforce: The worker with the order.
    """
    logger.warning('refused order of nation %s: %s of %s %s from %s to %s', nation, workforce.get_action(),
                   workforce.get_type(), workforce.get_id(), workforce.get_current_position(),
                   workforce.get_new_position())
