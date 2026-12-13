// Session / scenario / wind manager of the sailing simulator.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Info.h"
#include "SailingTypes.h"
#include "SailingSimulationManager.generated.h"

class ASailingBoat_v2;
class UGerstnerWaterWaves;
class UGerstnerWaterWaveGeneratorSimple;
class USoundBase;
class UAduioComponent;

/**
 * Owns the research session: the three scenarios, the wind that starts at zero and builds up,
 * the paused intro phase, pause / emergency stop and the ambient volume.
 *
 * It does not have to be placed in the level: ASailingSimulationManager::Get() spawns one on demand.
 * Place it in the level (or make a Blueprint of it) only if you want to edit the values below.
 */
UCLASS()
class SAILINGSIMULATOR_API ASailingSimulationManager : public AInfo
{
	GENERATED_BODY()

public:
	ASailingSimulationManager();

	/** Returns the manager of the world, spawning it when there is none yet. Null outside of game worlds. */
	static ASailingSimulationManager* Get(const UObject* WorldContextObject);

	virtual void Tick(float DeltaTime) override;

	// ---------------------------------------------------------------- configuration

	/** SCN_001..SCN_003. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Scenarios")
	TArray<FSailingScenario> Scenarios;

	/** Scenario selected when the level starts (0-based). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Scenarios", meta = (ClampMin = "0"))
	int32 DefaultScenarioIndex = 0;

	/** Time the world runs before the intro pause, so that the boat can settle on the water. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Scenarios", meta = (ClampMin = "0.0"))
	float IntroSettleSeconds = 8.0f;

	/** Angle between the bow and the direction the wind comes from when a scenario is selected (positive = starboard). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Wind", meta = (ClampMin = "-180.0", ClampMax = "180.0"))
	float InitialWindAngleOffBowDeg = 70.0f;

	/** How fast the wind follows its target, 1/s (smooths the operator's manual changes). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Wind", meta = (ClampMin = "0.01"))
	float WindInterpSpeed = 0.5f;

	/** Make the waves of the level grow with the wind. The waves authored in the level are treated as the strongest state. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Waves")
	bool bScaleWavesWithWind = true;

	/** Wind force (Beaufort) at which the waves have the amplitude authored in the level. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Waves", meta = (ClampMin = "0.5", ClampMax = "5.0"))
	float WavesFullAtBeaufort = 5.0f;

	/** Smallest wave amplitude (fraction of the authored one) used in calm weather. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Waves", meta = (ClampMin = "0.01", ClampMax = "1.0"))
	float MinWaveScale = 0.1f;

	/** How the wave height grows with the wind: 1 = in proportion to the Beaufort number, 2 = with its square.
	 *  2 follows the WMO sea-state table (about 0.2 m at 2 B, 1 m at 4 B, 2 m at 5 B when the level's waves are 2 m at full size). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Waves", meta = (ClampMin = "0.5", ClampMax = "3.0"))
	float WaveScaleExponent = 2.0f;

	/** Rotate the waves so that they travel with the wind. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Waves")
	bool bAlignWavesWithWind = true;

	/** Sound of small waves, played when the wind is calm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Audio")
	TObjectPtr<USoundBase> SmallWavesSound = nullptr;

	/** Sound of large waves, played when the wind is strong. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Audio")
	TObjectPtr<USoundBase> LargeWavesSound = nullptr;

	/** Sound of the hull creaking, played when the boat heels. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Audio")
	TObjectPtr<USoundBase> HullCreakSound = nullptr;

	/** Wind force (Beaufort) at which the hull creaking starts. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sailing|Audio", meta = (ClampMin = "0.0", ClampMax = "5.0"))
	float HullCreakMinBeaufort = 1.5f;

	// ---------------------------------------------------------------- session control

	/** Selects a scenario and goes back to the paused intro phase. */
	UFUNCTION(BlueprintCallable, Category = "Sailing|Session")
	void SelectScenario(int32 Index);

	/** Starts the selected scenario (from the intro) or resumes it (from a pause). */
	UFUNCTION(BlueprintCallable, Category = "Sailing|Session")
	void StartOrResume();

	/** Stops time. The scenario can be resumed. */
	UFUNCTION(BlueprintCallable, Category = "Sailing|Session")
	void Pause();

	/** Emergency stop / end of scenario: wind is removed and time is stopped. */
	UFUNCTION(BlueprintCallable, Category = "Sailing|Session")
	void Abort();

	/** Operator: changes the wind force by the given amount of Beaufort, on top of the scenario curve. */
	UFUNCTION(BlueprintCallable, Category = "Sailing|Wind")
	void AdjustWindOverride(float DeltaBeaufort);

	/** Changes the ambient volume (0..1) by the given amount. */
	UFUNCTION(BlueprintCallable, Category = "Sailing|Session")
	void AdjustVolume(float Delta);

	// ---------------------------------------------------------------- queries

	UFUNCTION(BlueprintPure, Category = "Sailing|Session")
	ESailingSimState GetState() const { return State; }

	UFUNCTION(BlueprintPure, Category = "Sailing|Session")
	bool IsRunning() const { return State == ESailingSimState::Running; }

	UFUNCTION(BlueprintPure, Category = "Sailing|Session")
	int32 GetScenarioIndex() const { return ScenarioIndex; }

	/** Seconds of the current scenario that have been simulated. */
	UFUNCTION(BlueprintPure, Category = "Sailing|Session")
	float GetElapsedSeconds() const { return ElapsedSeconds; }

	UFUNCTION(BlueprintPure, Category = "Sailing|Session")
	float GetVolume() const { return Volume; }

	/** Current wind force in Beaufort. */
	UFUNCTION(BlueprintPure, Category = "Sailing|Wind")
	float GetBeaufort() const { return CurrentBeaufort; }

	/** Current true wind speed in m/s. */
	UFUNCTION(BlueprintPure, Category = "Sailing|Wind")
	float GetWindSpeedMS() const { return BeaufortToMetersPerSecond(CurrentBeaufort); }

	/** Horizontal unit vector the wind blows towards (world space). */
	UFUNCTION(BlueprintPure, Category = "Sailing|Wind")
	FVector GetWindToDirection() const;

	/** World yaw (degrees) the wind comes from. */
	UFUNCTION(BlueprintPure, Category = "Sailing|Wind")
	float GetWindFromYawDeg() const { return WindFromYawDeg; }

	/** Largest heel the current scenario allows, in degrees. */
	UFUNCTION(BlueprintPure, Category = "Sailing|Session")
	float GetMaxHeelDeg() const;

	/** True wind speed (m/s) reached at the end of the ramp of the current scenario. */
	UFUNCTION(BlueprintPure, Category = "Sailing|Wind")
	float GetScenarioMaxWindSpeedMS() const;

	/** Length of the current scenario in seconds. */
	UFUNCTION(BlueprintPure, Category = "Sailing|Session")
	float GetScenarioDurationSeconds() const;

	/** Short text for the operator's screen. */
	FString GetStatusText() const;

	/** Status lines for the operator on screen. Hidden by default in VR, where they would float in front of the participant. */
	bool IsOperatorHudVisible() const { return bOperatorHudVisible; }
	void SetOperatorHudVisible(bool bVisible) { bOperatorHudVisible = bVisible; }

	static float BeaufortToMetersPerSecond(float Beaufort);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	const FSailingScenario* GetScenario() const;
	void SetState(ESailingSimState NewState);
	void ApplyEnginePause();
	void InitWindDirection();
	void CacheWaterWaves();
	void UpdateWaves(bool bForce);

	ESailingSimState State = ESailingSimState::Intro;
	int32 ScenarioIndex = 0;
	float ElapsedSeconds = 0.0f;
	float SettleSeconds = 0.0f;
	bool bSettling = true;

	float CurrentBeaufort = 0.0f;
	float WindOverrideBeaufort = 0.0f;
	float WindFromYawDeg = 0.0f;

	float Volume = 1.0f;
	float InitialVolume = 1.0f;

	bool bOperatorHudVisible = true;

	UPROPERTY(Transient)
	TObjectPtr<UGerstnerWaterWaves> CachedWaves = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UGerstnerWaterWaveGeneratorSimple> CachedWaveGenerator = nullptr;

	float BaseMinAmplitude = 0.0f;
	float BaseMaxAmplitude = 0.0f;
	float AppliedWaveScale = -1.0f;
	float AppliedWaveAngleDeg = 0.0f;
	bool bWaveAngleDirty = false;

	void InitAmbientAudio();
	void UpdateAmbientAudio(float DeltaTime);

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> SmallWavesAudioComp = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> LargeWavesAudioComp = nullptr;

	float NextHullCreakTimer = 4.0f;
};
