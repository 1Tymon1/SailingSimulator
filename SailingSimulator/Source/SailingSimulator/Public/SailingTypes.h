// Shared enums / structs of the sailing simulation.

#pragma once

#include "CoreMinimal.h"
#include "SailingTypes.generated.h"

/** State of a research session (see "Wizja Systemu" 4.3 and "Projekt interfejsu uzytkownika" 3). */
UENUM(BlueprintType)
enum class ESailingSimState : uint8
{
	/** Participant is inside, time is stopped, nothing has started yet. */
	Intro,
	/** Scenario is running, wind builds up from zero. */
	Running,
	/** Scenario stopped temporarily (menu or operator). */
	Paused,
	/** Scenario ended (time elapsed or emergency stop). */
	Finished
};

/** Interactive parts of the yacht (UPNL_005 "Osprzet jachtu"). The jib of the model is fixed, so it has no sheet. */
UENUM(BlueprintType)
enum class EBoatControl : uint8
{
	None,
	SteeringWheel,
	MainSheet
};

/** One research scenario (SCN_001..SCN_003). */
USTRUCT(BlueprintType)
struct FSailingScenario
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenario")
	FName Id = NAME_None;

	/** Wind force reached at the end of the ramp, in Beaufort (0..5). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenario", meta = (ClampMin = "0.0", ClampMax = "5.0"))
	float MaxBeaufort = 2.0f;

	/** Largest heel (roll) the scenario is allowed to produce, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenario", meta = (ClampMin = "0.0", ClampMax = "45.0"))
	float MaxHeelDeg = 10.0f;

	/** Total length of the scenario in seconds (documents ask for 10-15 minutes). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenario", meta = (ClampMin = "10.0"))
	float DurationSeconds = 720.0f;

	/** Time over which the wind grows from zero to MaxBeaufort, in seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenario", meta = (ClampMin = "1.0"))
	float RampSeconds = 300.0f;
};
