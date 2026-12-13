#include "SailingSimulationManager.h"
#include "SailingBoat_v2.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "PhysicsEngine/PhysicsSettings.h"

#include "WaterBodyActor.h"
#include "WaterBodyComponent.h"
#include "WaterWaves.h"
#include "GerstnerWaterWaves.h"

#include "Components/AudioComponent.h"
#include "Sound/SoundBase.h"

ASailingSimulationManager::ASailingSimulationManager()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;

	// SCN_001: light wind, small and slow heel.
	FSailingScenario ScenarioA;
	ScenarioA.Id = TEXT("SCN_001");
	ScenarioA.MaxBeaufort = 2.0f;
	ScenarioA.MaxHeelDeg = 10.0f;

	// SCN_002: 3-4 Beaufort, clear heel and noticeable waves.
	FSailingScenario ScenarioB;
	ScenarioB.Id = TEXT("SCN_002");
	ScenarioB.MaxBeaufort = 4.0f;
	ScenarioB.MaxHeelDeg = 20.0f;

	// SCN_003: 5 Beaufort, strong heel and irregular waves.
	FSailingScenario ScenarioC;
	ScenarioC.Id = TEXT("SCN_003");
	ScenarioC.MaxBeaufort = 5.0f;
	ScenarioC.MaxHeelDeg = 30.0f;

	Scenarios.Add(ScenarioA);
	Scenarios.Add(ScenarioB);
	Scenarios.Add(ScenarioC);
}

ASailingSimulationManager* ASailingSimulationManager::Get(const UObject* WorldContextObject)
{
	UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (!World || !World->IsGameWorld())
	{
		return nullptr;
	}

	for (TActorIterator<ASailingSimulationManager> It(World); It; ++It)
	{
		return *It;
	}

	FActorSpawnParameters SpawnParameters;
	SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return World->SpawnActor<ASailingSimulationManager>(ASailingSimulationManager::StaticClass(), FTransform::Identity, SpawnParameters);
}

float ASailingSimulationManager::BeaufortToMetersPerSecond(float Beaufort)
{
	// Empirical relation used by the WMO: v = 0.836 * B^(3/2) [m/s].
	return 0.836f * FMath::Pow(FMath::Max(Beaufort, 0.0f), 1.5f);
}

void ASailingSimulationManager::BeginPlay()
{
	Super::BeginPlay();

	InitialVolume = FApp::GetVolumeMultiplier();
	Volume = FMath::Clamp(InitialVolume, 0.0f, 1.0f);

	ScenarioIndex = Scenarios.IsValidIndex(DefaultScenarioIndex) ? DefaultScenarioIndex : 0;
	State = ESailingSimState::Intro;
	ElapsedSeconds = 0.0f;
	SettleSeconds = 0.0f;
	bSettling = IntroSettleSeconds > 0.0f;
	CurrentBeaufort = 0.0f;
	WindOverrideBeaufort = 0.0f;

	CacheWaterWaves();
	InitWindDirection();
	UpdateWaves(true);
	InitAmbientAudio();

	if (!bSettling)
	{
		ApplyEnginePause();
	}
}

void ASailingSimulationManager::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// The volume multiplier is global to the application (also to the editor), so give it back.
	FApp::SetVolumeMultiplier(InitialVolume);

	Super::EndPlay(EndPlayReason);
}

const FSailingScenario* ASailingSimulationManager::GetScenario() const
{
	return Scenarios.IsValidIndex(ScenarioIndex) ? &Scenarios[ScenarioIndex] : nullptr;
}

float ASailingSimulationManager::GetMaxHeelDeg() const
{
	const FSailingScenario* Scenario = GetScenario();
	return Scenario ? Scenario->MaxHeelDeg : 0.0f;
}

float ASailingSimulationManager::GetScenarioMaxWindSpeedMS() const
{
	const FSailingScenario* Scenario = GetScenario();
	return Scenario ? BeaufortToMetersPerSecond(Scenario->MaxBeaufort) : 0.0f;
}

float ASailingSimulationManager::GetScenarioDurationSeconds() const
{
	const FSailingScenario* Scenario = GetScenario();
	return Scenario ? Scenario->DurationSeconds : 0.0f;
}

FVector ASailingSimulationManager::GetWindToDirection() const
{
	// The wind blows away from the direction it comes from.
	const float ToYawRad = FMath::DegreesToRadians(WindFromYawDeg + 180.0f);
	return FVector(FMath::Cos(ToYawRad), FMath::Sin(ToYawRad), 0.0f);
}

void ASailingSimulationManager::SetState(ESailingSimState NewState)
{
	State = NewState;
	ApplyEnginePause();
}

void ASailingSimulationManager::ApplyEnginePause()
{
	// While the boat is still settling on the water the world keeps running, also in the intro.
	const bool bShouldPause = (State != ESailingSimState::Running) && !(State == ESailingSimState::Intro && bSettling);
	UGameplayStatics::SetGamePaused(this, bShouldPause);
}

void ASailingSimulationManager::SelectScenario(int32 Index)
{
	if (!Scenarios.IsValidIndex(Index))
	{
		return;
	}

	ScenarioIndex = Index;
	ElapsedSeconds = 0.0f;
	WindOverrideBeaufort = 0.0f;
	CurrentBeaufort = 0.0f;

	InitWindDirection();
	UpdateWaves(true);

	SetState(ESailingSimState::Intro);
}

void ASailingSimulationManager::StartOrResume()
{
	if (State == ESailingSimState::Intro || State == ESailingSimState::Paused)
	{
		SetState(ESailingSimState::Running);
	}
}

void ASailingSimulationManager::Pause()
{
	if (State == ESailingSimState::Running)
	{
		SetState(ESailingSimState::Paused);
	}
}

void ASailingSimulationManager::Abort()
{
	CurrentBeaufort = 0.0f;
	WindOverrideBeaufort = 0.0f;
	bSettling = false;
	UpdateWaves(true);
	SetState(ESailingSimState::Finished);
}

void ASailingSimulationManager::AdjustWindOverride(float DeltaBeaufort)
{
	// Keeps the resulting wind inside the 0..5 Beaufort range of the project.
	WindOverrideBeaufort = FMath::Clamp(WindOverrideBeaufort + DeltaBeaufort, -5.0f, 5.0f);

	const FSailingScenario* Scenario = GetScenario();
	float BaseBeaufort = 0.0f;
	if (Scenario && (State == ESailingSimState::Running || State == ESailingSimState::Paused))
	{
		const float RampAlpha = FMath::Clamp(ElapsedSeconds / FMath::Max(Scenario->RampSeconds, 1.0f), 0.0f, 1.0f);
		BaseBeaufort = Scenario->MaxBeaufort * FMath::SmoothStep(0.0f, 1.0f, RampAlpha);
	}

	CurrentBeaufort = FMath::Clamp(BaseBeaufort + WindOverrideBeaufort, 0.0f, 5.0f);
	UpdateWaves(true);
}

void ASailingSimulationManager::AdjustVolume(float Delta)
{
	Volume = FMath::Clamp(Volume + Delta, 0.0f, 1.0f);
	FApp::SetVolumeMultiplier(Volume);
	UpdateAmbientAudio(0.0f);
}

void ASailingSimulationManager::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	// Not called while the game is paused, so everything below only advances with simulated time.
	if (bSettling)
	{
		SettleSeconds += DeltaTime;
		if (SettleSeconds >= IntroSettleSeconds)
		{
			bSettling = false;
			if (State == ESailingSimState::Intro)
			{
				ApplyEnginePause();
			}
		}
	}

	float TargetBeaufort = 0.0f;
	const FSailingScenario* Scenario = GetScenario();

	if (State == ESailingSimState::Running && Scenario)
	{
		ElapsedSeconds += DeltaTime;

		const float RampAlpha = FMath::Clamp(ElapsedSeconds / FMath::Max(Scenario->RampSeconds, 1.0f), 0.0f, 1.0f);
		TargetBeaufort = Scenario->MaxBeaufort * FMath::SmoothStep(0.0f, 1.0f, RampAlpha) + WindOverrideBeaufort;
		TargetBeaufort = FMath::Clamp(TargetBeaufort, 0.0f, 5.0f);

		if (ElapsedSeconds >= Scenario->DurationSeconds)
		{
			Abort();
			return;
		}
	}

	CurrentBeaufort = FMath::FInterpTo(CurrentBeaufort, TargetBeaufort, DeltaTime, WindInterpSpeed);

	UpdateWaves(false);
	UpdateAmbientAudio(DeltaTime);
}

void ASailingSimulationManager::InitWindDirection()
{
	float BowYawDeg = 0.0f;

	if (const ASailingBoat_v2* Boat = Cast<ASailingBoat_v2>(UGameplayStatics::GetActorOfClass(this, ASailingBoat_v2::StaticClass())))
	{
		BowYawDeg = Boat->GetBowDirectionWorld().Rotation().Yaw;
	}

	WindFromYawDeg = FRotator::NormalizeAxis(BowYawDeg + InitialWindAngleOffBowDeg);
	bWaveAngleDirty = true;
}

void ASailingSimulationManager::CacheWaterWaves()
{
	CachedWaves = nullptr;
	CachedWaveGenerator = nullptr;

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	for (TActorIterator<AWaterBody> It(World); It; ++It)
	{
		const AWaterBody* WaterBody = *It;
		const UWaterBodyComponent* WaterComponent = WaterBody ? WaterBody->GetWaterBodyComponent() : nullptr;
		UWaterWavesBase* WavesBase = WaterComponent ? WaterComponent->GetWaterWaves() : nullptr;
		UGerstnerWaterWaves* Gerstner = WavesBase ? Cast<UGerstnerWaterWaves>(WavesBase->GetWaterWaves()) : nullptr;

		// Only waves that live inside the level are changed. A shared wave asset is left alone,
		// because changing it during play would also change the asset in the editor.
		if (!Gerstner || Gerstner->GetTypedOuter<AActor>() == nullptr)
		{
			continue;
		}

		UGerstnerWaterWaveGeneratorSimple* Generator = Cast<UGerstnerWaterWaveGeneratorSimple>(Gerstner->GerstnerWaveGenerator.Get());
		if (!Generator)
		{
			continue;
		}

		CachedWaves = Gerstner;
		CachedWaveGenerator = Generator;
		BaseMinAmplitude = Generator->MinAmplitude;
		BaseMaxAmplitude = Generator->MaxAmplitude;
		AppliedWaveAngleDeg = Generator->WindAngleDeg;
		AppliedWaveScale = -1.0f;
		return;
	}
}

void ASailingSimulationManager::UpdateWaves(bool bForce)
{
	if (!CachedWaves || !CachedWaveGenerator)
	{
		return;
	}

	// With asynchronous physics the buoyancy reads the wave list from another thread, so leave the waves untouched.
	if (UPhysicsSettings::Get()->bTickPhysicsAsync)
	{
		return;
	}

	bool bChanged = false;

	if (bScaleWavesWithWind)
	{
		const float WantedScale = FMath::Clamp(FMath::Pow(FMath::Clamp(CurrentBeaufort / FMath::Max(WavesFullAtBeaufort, 0.5f), 0.0f, 1.0f), FMath::Max(WaveScaleExponent, 0.5f)), MinWaveScale, 1.0f);
		if (AppliedWaveScale < 0.0f || FMath::Abs(WantedScale - AppliedWaveScale) > 0.03f || (bForce && !FMath::IsNearlyEqual(WantedScale, AppliedWaveScale)))
		{
			AppliedWaveScale = WantedScale;
			CachedWaveGenerator->MinAmplitude = FMath::Max(BaseMinAmplitude * WantedScale, 0.0001f);
			CachedWaveGenerator->MaxAmplitude = FMath::Max(BaseMaxAmplitude * WantedScale, 0.0001f);
			bChanged = true;
		}
	}

	if (bAlignWavesWithWind && bWaveAngleDirty)
	{
		// The generator angle is the direction the waves travel to, the same way the wind blows.
		const float WantedAngleDeg = FRotator::NormalizeAxis(WindFromYawDeg + 180.0f);
		if (!FMath::IsNearlyEqual(WantedAngleDeg, AppliedWaveAngleDeg, 0.5f))
		{
			AppliedWaveAngleDeg = WantedAngleDeg;
			CachedWaveGenerator->WindAngleDeg = WantedAngleDeg;
			bChanged = true;
		}
	}
	bWaveAngleDirty = false;

	if (bChanged)
	{
		CachedWaves->RecomputeWaves(false);
	}
}

FString ASailingSimulationManager::GetStatusText() const
{
	const FSailingScenario* Scenario = GetScenario();

	const TCHAR* StateText = TEXT("?");
	switch (State)
	{
	case ESailingSimState::Intro:    StateText = TEXT("INTRO (time stopped)"); break;
	case ESailingSimState::Running:  StateText = TEXT("RUNNING"); break;
	case ESailingSimState::Paused:   StateText = TEXT("PAUSED"); break;
	case ESailingSimState::Finished: StateText = TEXT("FINISHED / STOPPED"); break;
	default: break;
	}

	const int32 Elapsed = FMath::FloorToInt(ElapsedSeconds);
	const int32 Total = Scenario ? FMath::FloorToInt(Scenario->DurationSeconds) : 0;

	return FString::Printf(
		TEXT("%s | %s | %02d:%02d / %02d:%02d | wind %.1f B (%.1f m/s) from %.0f deg | max heel %.0f deg | volume %d%%"),
		Scenario ? *Scenario->Id.ToString() : TEXT("no scenario"),
		StateText,
		Elapsed / 60, Elapsed % 60,
		Total / 60, Total % 60,
		CurrentBeaufort,
		GetWindSpeedMS(),
		WindFromYawDeg,
		GetMaxHeelDeg(),
		FMath::RoundToInt(Volume * 100.0f));
}

void ASailingSimulationManager::InitAmbientAudio()
{
	if (SmallWavesSound)
	{
		SmallWavesAudioComp = UGameplayStatics::SpawnSound2D(this, SmallWavesSound, 0.35f, 1.0f, 0.0f, nullptr, false, false);
		if (SmallWavesAudioComp)
		{
			SmallWavesAudioComp->bIsUISound = false;
			SmallWavesAudioComp->Play();
		}
	}

	if (LargeWavesSound)
	{
		LargeWavesAudioComp = UGameplayStatics::SpawnSound2D(this, LargeWavesSound, 0.01f, 0.9f, 0.0f, nullptr, false, false);
		if (LargeWavesAudioComp)
		{
			LargeWavesAudioComp->bIsUISound = false;
			LargeWavesAudioComp->Play();
		}
	}

	NextHullCreakTimer = FMath::FRandRange(3.0f, 6.0f);
	UpdateAmbientAudio(0.0f);
}

void ASailingSimulationManager::UpdateAmbientAudio(float DeltaTime)
{
	// The Beaufort scale is 0..5 in this project, so the alpha is 0..1.
	const float WindAlpha = FMath::Clamp(CurrentBeaufort / 5.0f, 0.0f, 1.0f);

	// 1. Small waves / water sloshing
	if (SmallWavesAudioComp)
	{
		const float BaseSmallVol = LargeWavesSound
			? FMath::Lerp(0.35f, 0.15f, WindAlpha)
			: FMath::Lerp(0.25f, 1.0f, WindAlpha);
		const float SmallPitch = FMath::Lerp(1.05f, 0.82f, WindAlpha);

		SmallWavesAudioComp->SetVolumeMultiplier(BaseSmallVol * Volume);
		SmallWavesAudioComp->SetPitchMultiplier(SmallPitch);
	}

	// 2. Large waves / wind noise
	if (LargeWavesAudioComp)
	{
		const float BaseLargeVol = FMath::SmoothStep(0.15f, 1.0f, WindAlpha);
		const float LargePitch = FMath::Lerp(0.85f, 1.08f, WindAlpha);

		LargeWavesAudioComp->SetVolumeMultiplier(BaseLargeVol * Volume);
		LargeWavesAudioComp->SetPitchMultiplier(LargePitch);
	}

	// 3. Hull creaking, played when the boat heels. The frequency and volume increase with the wind.
	if (HullCreakSound && State == ESailingSimState::Running && CurrentBeaufort >= HullCreakMinBeaufort)
	{
		NextHullCreakTimer -= DeltaTime;
		if (NextHullCreakTimer <= 0.0f)
		{
			const float CreakAlpha = FMath::Clamp((CurrentBeaufort - HullCreakMinBeaufort) / FMath::Max(5.0f - HullCreakMinBeaufort, 0.5f), 0.0f, 1.0f);
			const float CreakVolume = FMath::Lerp(0.25f, 0.85f, CreakAlpha) * Volume;
			const float CreakPitch = FMath::FRandRange(0.88f, 1.12f);

			UGameplayStatics::PlaySound2D(this, HullCreakSound, CreakVolume, CreakPitch);

			const float MinInterval = FMath::Lerp(7.0f, 2.5f, CreakAlpha);
			const float MaxInterval = FMath::Lerp(11.0f, 4.5f, CreakAlpha);
			NextHullCreakTimer = FMath::FRandRange(MinInterval, MaxInterval);
		}
	}
}
