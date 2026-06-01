#!/usr/bin/env python3

from __future__ import annotations

import os
import sys
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from bot.client import BinanceClientError, BinanceTestnetClient
from bot.logging_config import setup_logging
from bot.models import OrderRequest, OrderResponse, OrderSide, OrderType
from bot.orders import OrderExecutionError, execute_order
from bot.validators import ValidationError

load_dotenv()

app = typer.Typer(
    name="trading-bot",
    help="🤖 Binance Futures Testnet Trading Bot — place orders from the command line.",
    rich_markup_mode="rich",
    no_args_is_help=True,
)
order_app = typer.Typer(
    name="order",
    help="Place trading orders (market, limit, stop-limit).",
    no_args_is_help=True,
)
app.add_typer(order_app, name="order")

console = Console()


def _get_client(verbose: bool = False) -> BinanceTestnetClient:
    api_key = os.getenv("BINANCE_TESTNET_API_KEY", "")
    api_secret = os.getenv("BINANCE_TESTNET_API_SECRET", "")

    if not api_key or not api_secret:
        console.print(
            Panel(
                "[bold red]Missing API credentials![/]\n\n"
                "Set the following environment variables or create a [cyan].env[/] file:\n"
                "  • BINANCE_TESTNET_API_KEY\n"
                "  • BINANCE_TESTNET_API_SECRET\n\n"
                "Copy [cyan].env.example[/] → [cyan].env[/] and fill in your keys.",
                title="⚠️  Configuration Error",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)

    setup_logging(log_level="DEBUG" if verbose else "INFO")
    return BinanceTestnetClient(api_key=api_key, api_secret=api_secret)


def _print_request_summary(order: OrderRequest) -> None:
    table = Table(
        title="📋 Order Request Summary",
        show_header=False,
        border_style="cyan",
        title_style="bold cyan",
        padding=(0, 2),
    )
    table.add_column("Field", style="bold")
    table.add_column("Value", style="white")

    table.add_row("Symbol", order.symbol.upper())
    table.add_row("Side", f"[green]{order.side.value}[/]" if order.side == OrderSide.BUY else f"[red]{order.side.value}[/]")
    table.add_row("Type", order.order_type.value)
    table.add_row("Quantity", str(order.quantity))

    if order.price is not None:
        table.add_row("Price", str(order.price))
    if order.stop_price is not None:
        table.add_row("Stop Price", str(order.stop_price))
    if order.order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT):
        table.add_row("Time in Force", order.time_in_force.value)

    console.print()
    console.print(table)


def _print_response(response: OrderResponse) -> None:
    is_success = response.status in ("NEW", "FILLED", "PARTIALLY_FILLED")
    status_color = "green" if is_success else "yellow"
    icon = "✅" if is_success else "⚠️"

    table = Table(
        title=f"{icon} Order Response",
        show_header=False,
        border_style=status_color,
        title_style=f"bold {status_color}",
        padding=(0, 2),
    )
    table.add_column("Field", style="bold")
    table.add_column("Value", style="white")

    table.add_row("Order ID", str(response.order_id))
    table.add_row("Symbol", response.symbol)
    table.add_row("Side", f"[green]{response.side}[/]" if response.side == "BUY" else f"[red]{response.side}[/]")
    table.add_row("Type", response.order_type)
    table.add_row("Status", f"[{status_color}]{response.status}[/]")
    table.add_row("Quantity", f"{response.executed_qty} / {response.orig_qty}")
    table.add_row("Avg Price", response.avg_price if response.avg_price != "0" else "—")

    if response.price and response.price != "0":
        table.add_row("Limit Price", response.price)
    if response.stop_price and response.stop_price != "0":
        table.add_row("Stop Price", response.stop_price)
    if response.time_in_force:
        table.add_row("Time in Force", response.time_in_force)

    console.print()
    console.print(table)

    if is_success:
        console.print(f"\n[bold green]✅ Order placed successfully![/] (ID: {response.order_id})\n")
    else:
        console.print(f"\n[bold yellow]⚠️  Order status: {response.status}[/]\n")


def _confirm_order() -> bool:
    return typer.confirm("\n🔔 Proceed with this order?", default=True)


def _handle_order(order: OrderRequest, verbose: bool, yes: bool) -> None:
    client = _get_client(verbose=verbose)

    _print_request_summary(order)

    if not yes and not _confirm_order():
        console.print("[dim]Order cancelled.[/]")
        raise typer.Exit(code=0)

    try:
        response = execute_order(client, order)
        _print_response(response)
    except ValidationError as exc:
        console.print(f"\n[bold red]❌ Validation Error:[/] {exc}\n")
        raise typer.Exit(code=1)
    except OrderExecutionError as exc:
        console.print(f"\n[bold red]❌ Execution Error:[/] {exc}\n")
        raise typer.Exit(code=1)
    except BinanceClientError as exc:
        console.print(f"\n[bold red]❌ API Error:[/] {exc}\n")
        raise typer.Exit(code=1)


@order_app.command("market")
def order_market(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair (e.g., BTCUSDT)."),
    side: str = typer.Option(..., "--side", help="Order side: BUY or SELL."),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order quantity."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt."),
) -> None:
    try:
        order_side = OrderSide(side.upper())
    except ValueError:
        console.print(f"[bold red]❌ Invalid side '{side}'. Must be BUY or SELL.[/]")
        raise typer.Exit(code=1)

    order = OrderRequest(
        symbol=symbol.upper(),
        side=order_side,
        order_type=OrderType.MARKET,
        quantity=quantity,
    )
    _handle_order(order, verbose, yes)


@order_app.command("limit")
def order_limit(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair (e.g., BTCUSDT)."),
    side: str = typer.Option(..., "--side", help="Order side: BUY or SELL."),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order quantity."),
    price: float = typer.Option(..., "--price", "-p", help="Limit price."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt."),
) -> None:
    try:
        order_side = OrderSide(side.upper())
    except ValueError:
        console.print(f"[bold red]❌ Invalid side '{side}'. Must be BUY or SELL.[/]")
        raise typer.Exit(code=1)

    order = OrderRequest(
        symbol=symbol.upper(),
        side=order_side,
        order_type=OrderType.LIMIT,
        quantity=quantity,
        price=price,
    )
    _handle_order(order, verbose, yes)


@order_app.command("stop-limit")
def order_stop_limit(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair (e.g., BTCUSDT)."),
    side: str = typer.Option(..., "--side", help="Order side: BUY or SELL."),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order quantity."),
    stop_price: float = typer.Option(..., "--stop-price", help="Stop trigger price."),
    price: Optional[float] = typer.Option(None, "--price", "-p", help="Limit price (optional; defaults to stop price)."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt."),
) -> None:
    try:
        order_side = OrderSide(side.upper())
    except ValueError:
        console.print(f"[bold red]❌ Invalid side '{side}'. Must be BUY or SELL.[/]")
        raise typer.Exit(code=1)

    order = OrderRequest(
        symbol=symbol.upper(),
        side=order_side,
        order_type=OrderType.STOP_LIMIT,
        quantity=quantity,
        stop_price=stop_price,
        price=price,
    )
    _handle_order(order, verbose, yes)


if __name__ == "__main__":
    app()
