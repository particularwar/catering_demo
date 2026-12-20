import asyncio

from app.services.business_calendar.MOM_holidays import (
    fetch_mom_public_holidays,
)


async def main():
    try:
        calendar = await fetch_mom_public_holidays()

        print("\nMOM API CONNECTION: SUCCESS")
        print(f"Total holidays: {len(calendar.holidays)}")
        print(f"Coverage: {calendar.coverage_start} to "
              f"{calendar.coverage_end}")

        print("\nFirst five records:")

        for holiday in calendar.holidays[:5]:
            print(
                f"{holiday.date} | "
                f"{holiday.name} | "
                f"{holiday.source}"
            )

        print("\nLast five records:")

        for holiday in calendar.holidays[-5:]:
            print(
                f"{holiday.date} | "
                f"{holiday.name} | "
                f"{holiday.source}"
            )

    except Exception as exc:
        print(f"\nMOM API TEST FAILED: {exc}")


if __name__ == "__main__":
    asyncio.run(main())
