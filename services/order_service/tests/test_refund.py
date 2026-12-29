"""Regression tests for explicit refund amounts in cents."""

from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

from services.order_service.services.order_service import OrderService
from shared.exceptions import ValidationError


class RefundTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.repo = AsyncMock()
        self.repo.get_by_id.return_value = SimpleNamespace(total=500, user_id="owner")
        self.kafka = AsyncMock()
        self.service = OrderService(self.repo, kafka_producer=self.kafka)
        self.service.get_order = AsyncMock()

    async def test_invalid_amount_does_not_change_order_or_publish(self) -> None:
        for amount in (0, -1, 501):
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                await self.service.refund_order("order", amount)
        self.repo.update.assert_not_awaited()
        self.kafka.publish.assert_not_awaited()

    async def test_only_omitted_amount_defaults_to_order_total(self) -> None:
        for amount, expected in ((None, 500), (125, 125), (500, 500)):
            with self.subTest(amount=amount):
                await self.service.refund_order("order", amount)
                payload = self.kafka.publish.await_args.kwargs["payload"]
                self.assertEqual(payload["refund_amount"], expected)
