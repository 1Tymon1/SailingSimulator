// Sailing yacht: buoyancy on the water plus a wind / sail / rudder model.
#include "SailingBoat_v2.h"
#include "SailingSimulationManager.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Components/TextRenderComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/PhysicsSettings.h"
#include "UObject/ConstructorHelpers.h"
#include "WaterBodyComponent.h"
#include "WaterBodyTypes.h"

namespace SailingBoatConstants
{
	/** Density of air, kg/m3. */
	const float AirDensity = 1.225f;

	/** Largest lift coefficient of a sail and the angle of attack where it is reached. */
	const float MaxLiftCoefficient = 1.3f;
	const float StallAngleDeg = 25.0f;

	/** Components carrying this tag are turned into the apparent wind like the flag. */
	const FName WindIndicatorTag(TEXT("WindIndicator"));

	/** Share of the physics linear damping that is given back along the bow (see UpdateSailing). */
	const float ForwardDampingCompensation = 0.95f;

	/** Names of the Blueprint components that carry the boom and the mainsail. */
	const FName MainSailPivotName(TEXT("MainSailPivot"));
	const FName MainSailName(TEXT("MainSail"));

	/** The belly of the mainsail changes side once the boom is this far (degrees) on the other side of the centre line. */
	const float SailBellySwitchDeg = 1.5f;

	/** How fast the belly of the mainsail goes over to the other side, mirror factor per second. */
	const float SailBellySwitchRate = 4.0f;

	/** Smallest mirror factor used while the belly goes over, so that the sail never becomes completely flat. */
	const float SailMirrorMin = 0.05f;

	void ConfigureRigMesh(UStaticMeshComponent* Component, UStaticMesh* Mesh, bool bInteractive)
	{
		if (!Component)
		{
			return;
		}

		Component->SetStaticMesh(Mesh);
		Component->SetCastShadow(false);
		Component->SetGenerateOverlapEvents(false);
		Component->SetCanEverAffectNavigation(false);
		Component->CanCharacterStepUpOn = ECB_No;
		Component->SetCollisionEnabled(bInteractive ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
		Component->SetCollisionResponseToAllChannels(ECR_Ignore);
		if (bInteractive)
		{
			// Only the pointer of the player (visibility trace) may hit it; nobody can stand on it or bump into it.
			Component->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		}
	}
}

// Sets default values
ASailingBoat_v2::ASailingBoat_v2()
{
 	// Set this actor to call Tick() every frame.  You can turn this off to improve performance if you don't need it.
	PrimaryActorTick.bCanEverTick = true;

	BoatMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoatMesh"));
	RootComponent = BoatMesh;

    BuoyancyComponent = CreateDefaultSubobject<UBuoyancyComponent>(TEXT("Buoyancy"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	// Main sheet handle: a small winch-like cylinder the player grabs with the pointer.
	MainSheetHandle = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("MainSheetHandle"));
	MainSheetHandle->SetupAttachment(BoatMesh);
	MainSheetHandle->SetUsingAbsoluteScale(true);
	MainSheetHandle->SetRelativeScale3D(FVector(0.2f, 0.2f, 0.3f));
	SailingBoatConstants::ConfigureRigMesh(MainSheetHandle, CylinderMesh.Object, true);

	// Flag that streams with the apparent wind.
	WindFlagPivot = CreateDefaultSubobject<USceneComponent>(TEXT("WindFlagPivot"));
	WindFlagPivot->SetupAttachment(BoatMesh);
	WindFlagPivot->SetUsingAbsoluteRotation(true);
	WindFlagPivot->SetUsingAbsoluteScale(true);

	WindFlagMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WindFlagMesh"));
	WindFlagMesh->SetupAttachment(WindFlagPivot);
	WindFlagMesh->SetRelativeLocation(FVector(42.0f, 0.0f, 0.0f));
	WindFlagMesh->SetRelativeScale3D(FVector(0.8f, 0.01f, 0.5f));
	SailingBoatConstants::ConfigureRigMesh(WindFlagMesh, CubeMesh.Object, false);
}

// Called when the game starts or when spawned
void ASailingBoat_v2::BeginPlay()
{
	Super::BeginPlay();
	
    if (!BoatMesh)
    {
        return;
    }

	// The Blueprint locks the rotation of the hull around X and Y. Heel and pitch are a core part of
	// the simulator, so the locks are removed here and the attitude is controlled in UpdateSailing().
	if (bEnableHeelAndPitch)
	{
		if (FBodyInstance* Body = BoatMesh->GetBodyInstance())
		{
			Body->bLockXRotation = false;
			Body->bLockYRotation = false;
		}
	}

    BoatMesh->SetSimulatePhysics(true);
	BoatMesh->SetLinearDamping(0.8f);
	BoatMesh->SetAngularDamping(8.0f);
	BoatMesh->SetEnableGravity(true);
    BoatMesh->SetMassOverrideInKg(NAME_None, 400.0f);

	if (bEnableHeelAndPitch)
	{
		if (FBodyInstance* Body = BoatMesh->GetBodyInstance())
		{
			// Heel and pitch are set by UpdateSailing(). With a very large rotational inertia neither the
			// buoyancy pontoons nor people walking on deck can turn the hull on their own.
			Body->InertiaTensorScale = FVector(FMath::Max(AttitudeInertiaScale, 1.0f));
			Body->UpdateMassProperties();

			// Rebuilds the lock constraint from the flags changed above.
			Body->CreateDOFLock();
		}
	}

	// The boat is placed level in the scene, so "up" of the hull is world up at this moment.
	UpAxisLocal = BoatMesh->GetComponentTransform().InverseTransformVectorNoScale(FVector::UpVector).GetSafeNormal();
	if (UpAxisLocal.IsNearlyZero())
	{
		UpAxisLocal = FVector::UpVector;
	}

	CacheHullFromPontoons();

    {
        TArray<USceneComponent*> Components;
        GetComponents<USceneComponent>(Components);

        for (USceneComponent* Component : Components)
        {
            if (!Component)
            {
                continue;
            }

            const FName ComponentName = Component->GetFName();

            if (ComponentName == TEXT("SteeringWheelPivot_1"))
            {
                SteeringWheelPivot = Component;
            }
            else if (ComponentName == TEXT("SteeringWheelVisual_1"))
            {
                SteeringWheelVisual =
                    Cast<UStaticMeshComponent>(Component);
            }
            else if (ComponentName == TEXT("SteeringWheelHitbox_1"))
            {
                SteeringWheelHitbox =
                    Cast<UBoxComponent>(Component);
            }
            else if (ComponentName == SailingBoatConstants::MainSailPivotName)
            {
                MainSailPivotComponent = Component;
            }
            else if (ComponentName == SailingBoatConstants::MainSailName)
            {
                MainSailComponent = Component;
            }

			if (Component->ComponentHasTag(SailingBoatConstants::WindIndicatorTag))
			{
				TaggedWindIndicators.Add(Component);
			}
        }

        if (!SteeringWheelPivot)
        {
            UE_LOG(LogTemp, Warning,
                TEXT("SteeringWheelPivot not found on %s"),
                *GetName());
        }

        if (!SteeringWheelVisual)
        {
            UE_LOG(LogTemp, Warning,
                TEXT("SteeringWheelVisual not found on %s"),
                *GetName());
        }

        if (!SteeringWheelHitbox)
        {
            UE_LOG(LogTemp, Warning,
                TEXT("SteeringWheelHitbox not found on %s"),
                *GetName());
        }
    }

	MainSheet = FMath::Clamp(InitialSheet, 0.0f, 1.0f);

	Manager = ASailingSimulationManager::Get(this);

	SetupRigComponents();
	SetupMainSail();
}

void ASailingBoat_v2::SetupMainSail()
{
	if (!MainSailPivotComponent)
	{
		UE_LOG(LogTemp, Warning, TEXT("No component named %s on %s: the boom and the mainsail will not move."),
			*SailingBoatConstants::MainSailPivotName.ToString(), *GetName());
		return;
	}

	// The boom turns around the mast, i.e. around the up axis of the hull, in the space of the component the pivot
	// is attached to. The model has the boom on the centre line, pointing aft.
	const USceneComponent* PivotParent = MainSailPivotComponent->GetAttachParent();
	if (PivotParent != BoatMesh)
	{
		UE_LOG(LogTemp, Warning, TEXT("%s is not attached to BoatMesh on %s: the boom may turn around a wrong axis."),
			*SailingBoatConstants::MainSailPivotName.ToString(), *GetName());
	}
	MainSailPivotBaseRotation = MainSailPivotComponent->GetRelativeRotation().Quaternion();

	const FVector BowLocal = BowAxisLocal.GetSafeNormal();
	const FVector StarLocal = FVector::CrossProduct(UpAxisLocal, BowLocal).GetSafeNormal();
	const FVector TurnedAft = FQuat(UpAxisLocal, FMath::DegreesToRadians(10.0f)).RotateVector(-BowLocal);
	BoomYawSign = (FVector::DotProduct(TurnedAft, StarLocal) >= 0.0f) ? 1.0f : -1.0f;

	BoomAngleDeg = 0.0f;
	SailBellySide = 1.0f;
	SailMirror = 1.0f;

	if (MainSailComponent)
	{
		MainSailBaseScale = MainSailComponent->GetRelativeScale3D();

		// Axis of the sail component that points to starboard while the boom is on the centre line.
		const FTransform SailInHull = MainSailComponent->GetComponentTransform().GetRelativeTransform(BoatMesh->GetComponentTransform());
		const FVector StarInSail = SailInHull.InverseTransformVectorNoScale(StarLocal);
		const FVector AbsStar = StarInSail.GetAbs();
		SailMirrorAxis = (AbsStar.X >= AbsStar.Y && AbsStar.X >= AbsStar.Z) ? 0 : ((AbsStar.Y >= AbsStar.Z) ? 1 : 2);
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("No component named %s on %s: the belly of the mainsail will not change side."),
			*SailingBoatConstants::MainSailName.ToString(), *GetName());
	}
}

void ASailingBoat_v2::UpdateMainSail(float DeltaTime)
{
	if (!MainSailPivotComponent || DeltaTime <= 0.0f)
	{
		return;
	}

	// The boom goes out to leeward as far as the wind blows it, but never further than the sheet allows.
	// Same angle as in ComputeSailForce. In a calm it stays where it is; hauling in the sheet still pulls it in.
	const float SheetLimit = GetSheetLimitDeg(MainSheet);
	float TargetDeg = FMath::Clamp(BoomAngleDeg, -SheetLimit, SheetLimit);
	if (ApparentWindSpeedMS >= BoomCalmWindMS)
	{
		const float SailAngle = FMath::Min(FMath::Abs(ApparentWindAngleDeg), SheetLimit);
		// Wind from starboard (positive angle) blows the boom out to port (negative angle).
		TargetDeg = (ApparentWindAngleDeg >= 0.0f) ? -SailAngle : SailAngle;
	}

	const float MaxStep = FMath::Max(MaxBoomSwingRateDeg, 5.0f) * DeltaTime;
	const float Step = (TargetDeg - BoomAngleDeg) * FMath::Min(FMath::Max(BoomResponse, 0.1f) * DeltaTime, 1.0f);
	BoomAngleDeg += FMath::Clamp(Step, -MaxStep, MaxStep);

	// The sheet holds the boom: it can never be further out than the sheet allows.
	BoomAngleDeg = FMath::Clamp(BoomAngleDeg, -SheetLimit, SheetLimit);

	const FQuat Swing(UpAxisLocal, FMath::DegreesToRadians(BoomYawSign * BoomAngleDeg));
	MainSailPivotComponent->SetRelativeRotation(Swing * MainSailPivotBaseRotation);

	if (!MainSailComponent || !bMirrorMainSailToLeeward)
	{
		return;
	}

	// The belly of the sail goes over once the boom is clearly on the other side of the centre line.
	if (BoomAngleDeg > SailingBoatConstants::SailBellySwitchDeg)
	{
		SailBellySide = 1.0f;
	}
	else if (BoomAngleDeg < -SailingBoatConstants::SailBellySwitchDeg)
	{
		SailBellySide = -1.0f;
	}

	SailMirror = FMath::FInterpConstantTo(SailMirror, SailBellySide, DeltaTime, SailingBoatConstants::SailBellySwitchRate);
	const float Mirror = (FMath::Abs(SailMirror) < SailingBoatConstants::SailMirrorMin)
		? SailingBoatConstants::SailMirrorMin * SailBellySide
		: SailMirror;

	FVector Scale = MainSailBaseScale;
	Scale[SailMirrorAxis] *= Mirror;
	if (!MainSailComponent->GetRelativeScale3D().Equals(Scale, 1.e-4))
	{
		MainSailComponent->SetRelativeScale3D(Scale);
	}
}

void ASailingBoat_v2::SetupRigComponents()
{
	const FVector Fwd = GetBowDirectionWorld();
	const FVector Up = FVector::UpVector;
	const FVector Star = FVector::CrossProduct(Up, Fwd);
	const FVector Anchor = SteeringWheelPivot ? SteeringWheelPivot->GetComponentLocation() : BoatMesh->GetComponentLocation();

	auto PlaceIfUnset = [this](USceneComponent* Component, const FVector& WorldLocation)
	{
		if (Component && bAutoPlaceRigComponents && Component->GetRelativeLocation().IsNearlyZero(0.5f))
		{
			Component->SetWorldLocation(WorldLocation);
		}
	};

	// Guessed places around the steering wheel: the main sheet in front of the helmsman on the starboard side,
	// the flag behind and above him. Meant to be corrected by hand in the Blueprint.
	PlaceIfUnset(MainSheetHandle, Anchor + Fwd * 45.0f + Star * 95.0f - Up * 5.0f);
	PlaceIfUnset(WindFlagPivot, Anchor - Fwd * 300.0f + Up * 220.0f);

	auto Tint = [](UStaticMeshComponent* Component, const FLinearColor& Color)
	{
		if (!Component)
		{
			return;
		}
		if (UMaterialInstanceDynamic* Material = Component->CreateAndSetMaterialInstanceDynamic(0))
		{
			Material->SetVectorParameterValue(TEXT("Color"), Color);
		}
	};

	Tint(MainSheetHandle, FLinearColor(0.05f, 0.25f, 0.9f));
	Tint(WindFlagMesh, FLinearColor(0.85f, 0.05f, 0.05f));

	if (bShowSheetLabels)
	{
		MainSheetLabel = CreateSheetLabel(MainSheetHandle);
	}
}

UTextRenderComponent* ASailingBoat_v2::CreateSheetLabel(UStaticMeshComponent* Handle)
{
	if (!Handle || !BoatMesh)
	{
		return nullptr;
	}

	UTextRenderComponent* Label = NewObject<UTextRenderComponent>(this);
	if (!Label)
	{
		return nullptr;
	}

	Label->SetupAttachment(BoatMesh);
	Label->SetUsingAbsoluteLocation(true);
	Label->SetUsingAbsoluteRotation(true);
	Label->SetUsingAbsoluteScale(true);
	Label->SetHorizontalAlignment(EHTA_Center);
	Label->SetVerticalAlignment(EVRTA_TextCenter);
	Label->SetWorldSize(9.0f);
	Label->SetTextRenderColor(FColor::White);
	Label->SetCastShadow(false);
	Label->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Label->RegisterComponent();
	return Label;
}

// Called every frame
void ASailingBoat_v2::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (!BoatMesh)
	{
		return;
	}

	// A long frame must not blow up the integrators.
	const float StepTime = FMath::Clamp(DeltaTime, 0.0f, 0.1f);

	if (!FMath::IsNearlyZero(ThrottleInput))
	{
		AddSheet(EBoatControl::MainSheet, ThrottleInput * KeyboardSheetRate * StepTime);
	}

	UpdateSailing(StepTime);
	UpdateMainSail(StepTime);
	ApplySpeedLimit();
	UpdateWindIndicators(StepTime);
	UpdateSheetLabels();

	if (bShowDebug)
	{
		DrawPontoons();
	}
}

FVector ASailingBoat_v2::GetBowDirectionWorld() const
{
	FVector Fwd = BoatMesh ? BoatMesh->GetComponentTransform().TransformVectorNoScale(BowAxisLocal) : GetActorForwardVector();
	Fwd.Z = 0.0f;
	if (!Fwd.Normalize())
	{
		Fwd = FVector::ForwardVector;
	}
	return Fwd;
}

FVector ASailingBoat_v2::GetHullUpWorld() const
{
	return BoatMesh ? BoatMesh->GetComponentTransform().TransformVectorNoScale(UpAxisLocal).GetSafeNormal() : FVector::UpVector;
}

void ASailingBoat_v2::UpdateSailing(float DeltaTime)
{
	if (!BoatMesh->IsSimulatingPhysics() || DeltaTime <= 0.0f)
	{
		return;
	}

	// ------------------------------------------------------------ frame of the boat
	// Fwd: where the bow points, Star: starboard, both horizontal. Up: world up.
	const FVector Fwd = GetBowDirectionWorld();
	const FVector Up = FVector::UpVector;
	const FVector Star = FVector::CrossProduct(Up, Fwd);

	const FVector HullUp = BoatMesh->GetComponentTransform().TransformVectorNoScale(UpAxisLocal);
	HeelDeg = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(HullUp, Star), HullUp.Z));
	PitchDeg = FMath::RadiansToDegrees(FMath::Atan2(-FVector::DotProduct(HullUp, Fwd), HullUp.Z));

	const FVector Velocity = BoatMesh->GetPhysicsLinearVelocity();
	const float ForwardSpeed = FVector::DotProduct(Velocity, Fwd) / 100.0f;   // m/s
	const float LateralSpeed = FVector::DotProduct(Velocity, Star) / 100.0f;  // m/s, positive to starboard
	ForwardSpeedMS = ForwardSpeed;

	// ------------------------------------------------------------ apparent wind
	const float TrueWindSpeed = Manager ? Manager->GetWindSpeedMS() : 0.0f;
	const FVector TrueWindTo = Manager ? Manager->GetWindToDirection() : Fwd;

	// Velocity of the air relative to the boat, m/s.
	const FVector AirVelocity = TrueWindTo * TrueWindSpeed - (Fwd * ForwardSpeed + Star * LateralSpeed);
	ApparentWindSpeedMS = AirVelocity.Size();
	if (ApparentWindSpeedMS > 0.01f)
	{
		ApparentWindFlowDir = AirVelocity / ApparentWindSpeedMS;
	}

	// Direction the wind comes from, as an angle off the bow (positive = from starboard).
	const FVector FromDir = -ApparentWindFlowDir;
	ApparentWindAngleDeg = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(FromDir, Star), FVector::DotProduct(FromDir, Fwd)));

	// The sails swing to the side the wind blows to.
	const FVector Lee = (ApparentWindAngleDeg >= 0.0f) ? -Star : Star;
	const float AbsWindAngle = FMath::Abs(ApparentWindAngleDeg);

	// ------------------------------------------------------------ sail force (Newton), mainsail only
	const FVector SailForce =
		ComputeSailForce(MainSailAreaM2, MainSheet, AbsWindAngle, ApparentWindSpeedMS, ApparentWindFlowDir, Fwd, Lee);

	const float Mass = FMath::Max(DisplacementKg, 100.0f);
	const float SideForce = FVector::DotProduct(SailForce, Star);

	// ------------------------------------------------------------ translation
	// The physics body has a linear damping that keeps the buoyancy calm. Along the bow most of it is
	// given back, so that the hull resistance below decides how fast the boat sails.
	float ForwardAccel = FVector::DotProduct(SailForce, Fwd) / Mass;
	ForwardAccel -= HullLinearResistance * ForwardSpeed + HullQuadraticResistance * ForwardSpeed * FMath::Abs(ForwardSpeed);
	ForwardAccel += SailingBoatConstants::ForwardDampingCompensation * BoatMesh->GetLinearDamping() * ForwardSpeed;

	float LateralAccel = SideForce / Mass;
	LateralAccel -= LateralResistance * LateralSpeed;

	const FVector LinearAccel = (Fwd * ForwardAccel + Star * LateralAccel) * 100.0f;   // cm/s2
	if (!LinearAccel.ContainsNaN())
	{
		BoatMesh->AddForce(LinearAccel, NAME_None, true);
	}

	// ------------------------------------------------------------ rotation
	// Rotation axes: a positive angular velocity around HeelAxis pushes the starboard side down,
	// around PitchAxis lifts the bow, around Up turns the bow to starboard.
	const FVector HeelAxis = FVector::CrossProduct(Up, Star);
	const FVector PitchAxis = FVector::CrossProduct(Fwd, Up);

	const FVector AngularVelocity = BoatMesh->GetPhysicsAngularVelocityInDegrees();
	const float AngularDamping = BoatMesh->GetAngularDamping();

	// Rudder: the boat turns only while it moves through the water (and the other way round when it drifts backwards).
	const float RudderEffect = FMath::Clamp(ForwardSpeed / FMath::Max(RudderFullEffectSpeedMS, 0.1f), -1.0f, 1.0f);
	const float WantedYawRate = SteeringInput * MaxYawRateDeg * RudderEffect;
	const float YawRate = FVector::DotProduct(AngularVelocity, Up);
	const float YawAccel = (WantedYawRate - YawRate) * YawResponse + AngularDamping * WantedYawRate;

	if (bEnableHeelAndPitch)
	{
		// Heel caused by the sails: the side force compared with the strongest one the scenario can produce.
		float WantedSailHeel = 0.0f;
		float HeelLimit = 30.0f;
		if (Manager)
		{
			HeelLimit = FMath::Max(Manager->GetMaxHeelDeg(), 1.0f);
			const float ReferenceWind = FMath::Max(Manager->GetScenarioMaxWindSpeedMS() * 1.2f, 1.0f);
			const float ReferenceForce = 0.5f * SailingBoatConstants::AirDensity * FMath::Max(MainSailAreaM2, 1.0f) * FMath::Square(ReferenceWind) * 1.2f;
			WantedSailHeel = HeelLimit * FMath::Clamp(SideForce / ReferenceForce, -1.0f, 1.0f);
		}
		SailHeelDeg = FMath::FInterpTo(SailHeelDeg, WantedSailHeel, DeltaTime, 0.8f);

		// Slope of the waves under the hull.
		float WantedWaveHeel = 0.0f;
		float WantedWavePitch = 0.0f;
		const FVector Center = BoatMesh->GetComponentTransform().TransformPosition(HullCenterLocal);
		const float HalfLength = HullLengthCm * 0.5f;
		const float HalfBeam = HullBeamCm * 0.5f;
		float BowHeight = 0.0f, SternHeight = 0.0f, StarHeight = 0.0f, PortHeight = 0.0f;
		if (SampleWaterHeight(Center + Fwd * HalfLength, BowHeight) &&
			SampleWaterHeight(Center - Fwd * HalfLength, SternHeight) &&
			SampleWaterHeight(Center + Star * HalfBeam, StarHeight) &&
			SampleWaterHeight(Center - Star * HalfBeam, PortHeight))
		{
			WantedWavePitch = WavePitchGain * FMath::RadiansToDegrees(FMath::Atan2(BowHeight - SternHeight, FMath::Max(HullLengthCm, 1.0f)));
			WantedWaveHeel = WaveRollGain * FMath::RadiansToDegrees(FMath::Atan2(PortHeight - StarHeight, FMath::Max(HullBeamCm, 1.0f)));
		}
		WaveHeelDeg = FMath::FInterpTo(WaveHeelDeg, WantedWaveHeel, DeltaTime, 4.0f);
		WavePitchDeg = FMath::FInterpTo(WavePitchDeg, WantedWavePitch, DeltaTime, 4.0f);

		// The total heel never leaves the range of the scenario.
		const float TargetHeel = FMath::Clamp(SailHeelDeg + WaveHeelDeg, -HeelLimit, HeelLimit);
		const float TargetPitch = FMath::Clamp(WavePitchDeg, -MaxPitchDeg, MaxPitchDeg);

		// The hull is turned towards the wanted attitude at a limited rate. Yaw is left to the physics.
		const float RateLimit = FMath::Max(MaxAttitudeRateDeg, 1.0f);
		const float HeelRate = FMath::Clamp((TargetHeel - HeelDeg) * AttitudeResponse, -RateLimit, RateLimit);
		const float PitchRate = FMath::Clamp((TargetPitch - PitchDeg) * AttitudeResponse, -RateLimit, RateLimit);

		const FVector WantedAngularVelocity = Up * YawRate + HeelAxis * HeelRate + PitchAxis * PitchRate;   // deg/s
		if (!WantedAngularVelocity.ContainsNaN())
		{
			BoatMesh->SetPhysicsAngularVelocityInDegrees(WantedAngularVelocity);
		}

		LevelPontoons(HullUp);
	}

	if (FMath::IsFinite(YawAccel))
	{
		BoatMesh->AddTorqueInDegrees(Up * YawAccel, NAME_None, true);   // deg/s2
	}

	if (bShowDebug)
	{
		DrawDebug(Fwd, Star);
	}
}

FVector ASailingBoat_v2::ComputeSailForce(float AreaM2, float Sheet, float AbsWindAngleDeg, float WindSpeedMS, const FVector& FlowDir, const FVector& Fwd, const FVector& Lee) const
{
	if (AreaM2 <= 0.0f || WindSpeedMS < 0.05f)
	{
		return FVector::ZeroVector;
	}

	const float DynamicPressure = 0.5f * SailingBoatConstants::AirDensity * WindSpeedMS * WindSpeedMS;   // Pa

	// The sheet limits how far the sail can swing out. Below that limit the sail lies in the wind and flaps.
	// UpdateMainSail() shows the boom at this same angle.
	const float MaxAngle = GetSheetLimitDeg(Sheet);
	const float SailAngle = FMath::Min(AbsWindAngleDeg, MaxAngle);
	const float AttackAngle = AbsWindAngleDeg - SailAngle;

	if (AttackAngle < 0.5f)
	{
		// Flapping sail: only a little drag.
		return FlowDir * (DynamicPressure * AreaM2 * 0.05f);
	}

	// Lift grows up to the stall angle and fades until the sail stands square to the wind; drag grows all the way.
	const float StallAngle = SailingBoatConstants::StallAngleDeg;
	float Lift = 0.0f;
	if (AttackAngle <= StallAngle)
	{
		Lift = SailingBoatConstants::MaxLiftCoefficient * FMath::Sin(UE_HALF_PI * AttackAngle / StallAngle);
	}
	else if (AttackAngle < 90.0f)
	{
		Lift = SailingBoatConstants::MaxLiftCoefficient * FMath::Cos(UE_HALF_PI * (AttackAngle - StallAngle) / (90.0f - StallAngle));
	}
	const float DragSine = FMath::Sin(FMath::DegreesToRadians(FMath::Min(AttackAngle, 90.0f)));
	const float Drag = 0.08f + 1.15f * DragSine * DragSine;

	// Chord of the sail: from the mast aft, swung out to leeward by SailAngle.
	const float SailAngleRad = FMath::DegreesToRadians(SailAngle);
	const FVector Chord = -Fwd * FMath::Cos(SailAngleRad) + Lee * FMath::Sin(SailAngleRad);

	// Side of the sail the wind pushes towards.
	FVector SailNormal = FVector::CrossProduct(FVector::UpVector, Chord);
	if (FVector::DotProduct(SailNormal, FlowDir) < 0.0f)
	{
		SailNormal = -SailNormal;
	}

	// Lift acts across the wind, on the side of the sail normal.
	FVector LiftDir = FVector::CrossProduct(FVector::UpVector, FlowDir);
	if (FVector::DotProduct(LiftDir, SailNormal) < 0.0f)
	{
		LiftDir = -LiftDir;
	}

	return (LiftDir * Lift + FlowDir * Drag) * (DynamicPressure * AreaM2);
}

float ASailingBoat_v2::GetSheetLimitDeg(float Sheet) const
{
	return FMath::Lerp(MaxSailAngleDeg, MinSailAngleDeg, FMath::Clamp(Sheet, 0.0f, 1.0f));
}

void ASailingBoat_v2::CacheHullFromPontoons()
{
	BasePontoonLocations.Reset();
	HullCenterLocal = FVector::ZeroVector;

	if (!BuoyancyComponent || !BoatMesh)
	{
		return;
	}

	for (const FSphericalPontoon& Pontoon : BuoyancyComponent->BuoyancyData.Pontoons)
	{
		BasePontoonLocations.Add(Pontoon.RelativeLocation);
	}

	const FVector BowLocal = BowAxisLocal.GetSafeNormal();
	const FVector StarLocal = FVector::CrossProduct(UpAxisLocal, BowLocal).GetSafeNormal();
	const FVector HullScale = BoatMesh->GetComponentTransform().GetScale3D();

	if (!bAutoHullSizeFromPontoons || BasePontoonLocations.Num() < 2 || BowLocal.IsNearlyZero() || StarLocal.IsNearlyZero() ||
		FMath::IsNearlyZero(HullScale.X) || FMath::IsNearlyZero(HullScale.Y) || FMath::IsNearlyZero(HullScale.Z))
	{
		return;
	}

	// Extent of the pontoons along the bow and across it, in cm.
	double MinBow = TNumericLimits<double>::Max(), MaxBow = TNumericLimits<double>::Lowest();
	double MinStar = TNumericLimits<double>::Max(), MaxStar = TNumericLimits<double>::Lowest();
	double SumUp = 0.0;

	for (const FVector& Location : BasePontoonLocations)
	{
		const FVector Scaled = Location * HullScale;
		const double AlongBow = FVector::DotProduct(Scaled, BowLocal);
		const double AlongStar = FVector::DotProduct(Scaled, StarLocal);
		MinBow = FMath::Min(MinBow, AlongBow);
		MaxBow = FMath::Max(MaxBow, AlongBow);
		MinStar = FMath::Min(MinStar, AlongStar);
		MaxStar = FMath::Max(MaxStar, AlongStar);
		SumUp += FVector::DotProduct(Scaled, UpAxisLocal);
	}

	if (MaxBow - MinBow >= 100.0)
	{
		HullLengthCm = static_cast<float>(MaxBow - MinBow);
	}
	if (MaxStar - MinStar >= 50.0)
	{
		HullBeamCm = static_cast<float>(MaxStar - MinStar);
	}

	const FVector CenterScaled =
		BowLocal * ((MinBow + MaxBow) * 0.5) +
		StarLocal * ((MinStar + MaxStar) * 0.5) +
		UpAxisLocal * (SumUp / BasePontoonLocations.Num());
	HullCenterLocal = CenterScaled / HullScale;
}

void ASailingBoat_v2::LevelPontoons(const FVector& HullUp)
{
	if (!bLevelPontoons || !BuoyancyComponent || !BoatMesh || BasePontoonLocations.Num() == 0)
	{
		return;
	}

	// With asynchronous physics the buoyancy reads its pontoons from another thread, so leave them untouched.
	if (UPhysicsSettings::Get()->bTickPhysicsAsync)
	{
		return;
	}

	TArray<FSphericalPontoon>& Pontoons = BuoyancyComponent->BuoyancyData.Pontoons;
	if (Pontoons.Num() != BasePontoonLocations.Num())
	{
		return;
	}

	const FTransform& HullTransform = BoatMesh->GetComponentTransform();
	const FQuat HullRotation = HullTransform.GetRotation();
	const FVector HullScale = HullTransform.GetScale3D();
	if (FMath::IsNearlyZero(HullScale.X) || FMath::IsNearlyZero(HullScale.Y) || FMath::IsNearlyZero(HullScale.Z))
	{
		return;
	}

	// Rotation that brings the heeled hull back upright without changing its heading.
	const FQuat Leveling = FQuat::FindBetweenNormals(HullUp.GetSafeNormal(), FVector::UpVector);

	for (int32 Index = 0; Index < Pontoons.Num(); ++Index)
	{
		// Where the pontoon would be if the hull were upright, expressed in the space of the heeled hull.
		const FVector LevelOffset = Leveling.RotateVector(HullRotation.RotateVector(BasePontoonLocations[Index] * HullScale));
		const FVector NewLocation = HullRotation.UnrotateVector(LevelOffset) / HullScale;
		if (!NewLocation.ContainsNaN())
		{
			Pontoons[Index].RelativeLocation = NewLocation;
		}
	}
}

bool ASailingBoat_v2::SampleWaterHeight(const FVector& WorldLocation, float& OutHeight) const
{
	if (!BuoyancyComponent)
	{
		return false;
	}

	const UBuoyancyComponent* Buoyancy = BuoyancyComponent;
	for (const UWaterBodyComponent* WaterBody : Buoyancy->GetCurrentWaterBodyComponents())
	{
		if (!WaterBody)
		{
			continue;
		}

		const auto Result = WaterBody->TryQueryWaterInfoClosestToWorldLocation(
			WorldLocation, EWaterBodyQueryFlags::ComputeLocation | EWaterBodyQueryFlags::IncludeWaves);
		if (Result.HasValue())
		{
			OutHeight = static_cast<float>(Result.GetValue().GetWaterSurfaceLocation().Z);
			return true;
		}
	}

	return false;
}

void ASailingBoat_v2::UpdateWindIndicators(float DeltaTime)
{
	FlagFlutterTime += DeltaTime;

	// In a calm the flag hangs down, in a breeze it streams with the wind and flutters.
	const float Strength = FMath::Clamp(ApparentWindSpeedMS / 4.0f, 0.0f, 1.0f);
	const float Flutter = FMath::Sin(FlagFlutterTime * (6.0f + 8.0f * Strength)) * 12.0f * Strength;
	const FRotator IndicatorRotation(FMath::Lerp(-80.0f, 0.0f, Strength), ApparentWindFlowDir.Rotation().Yaw + Flutter, 0.0f);

	if (WindFlagPivot)
	{
		WindFlagPivot->SetWorldRotation(IndicatorRotation);
	}

	for (USceneComponent* Indicator : TaggedWindIndicators)
	{
		if (Indicator)
		{
			Indicator->SetWorldRotation(IndicatorRotation);
		}
	}
}

void ASailingBoat_v2::UpdateSheetLabels()
{
	if (!MainSheetLabel)
	{
		return;
	}

	const APlayerCameraManager* CameraManager = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector CameraLocation = CameraManager ? CameraManager->GetCameraLocation() : FVector::ZeroVector;

	auto UpdateLabel = [&CameraLocation](UTextRenderComponent* Label, const UStaticMeshComponent* Handle, float Sheet, int32& ShownPercent, const TCHAR* Name)
	{
		if (!Label || !Handle)
		{
			return;
		}

		const FVector LabelLocation = Handle->GetComponentLocation() + FVector(0.0f, 0.0f, 30.0f);
		Label->SetWorldLocation(LabelLocation);

		// Text is readable from the side its X axis points to: turn it to the camera.
		const FVector ToCamera = CameraLocation - LabelLocation;
		Label->SetWorldRotation(FRotator(0.0f, ToCamera.Rotation().Yaw, 0.0f));

		const int32 Percent = FMath::RoundToInt(Sheet * 100.0f);
		if (Percent != ShownPercent)
		{
			ShownPercent = Percent;
			Label->SetText(FText::FromString(FString::Printf(TEXT("%s %d%%"), Name, Percent)));
		}
	};

	UpdateLabel(MainSheetLabel, MainSheetHandle, MainSheet, LabelPercentMain, TEXT("GROT"));
}

void ASailingBoat_v2::DrawPontoons(){
    if (!BuoyancyComponent) return;

    for (FSphericalPontoon& Pontoon : BuoyancyComponent->BuoyancyData.Pontoons)
    {
        // Oblicz pozycje swiatowa pontonu
        FVector WorldPos = GetActorTransform().TransformPosition(
                               Pontoon.RelativeLocation);

        DrawDebugSphere(
            GetWorld(),
            WorldPos,
            Pontoon.Radius,  // rozmiar sfery debug
            8,
            FColor::Green,
            false,
            0.0f
        );
    }
}

void ASailingBoat_v2::DrawDebug(const FVector& Fwd, const FVector& Star) const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const FVector Origin = GetActorLocation() + FVector(0.0f, 0.0f, 150.0f);

	// Red = bow, green = starboard, cyan = where the apparent wind blows to.
	DrawDebugLine(World, Origin, Origin + Fwd * 300.0f, FColor::Red, false, 0.0f, 0, 5.0f);
	DrawDebugLine(World, Origin, Origin + Star * 300.0f, FColor::Green, false, 0.0f, 0, 5.0f);
	DrawDebugLine(World, Origin, Origin + ApparentWindFlowDir * (50.0f + 40.0f * ApparentWindSpeedMS), FColor::Cyan, false, 0.0f, 0, 5.0f);
}

void ASailingBoat_v2::SetThrottle(float value){
	ThrottleInput = FMath::Clamp(value, -1.0f, 1.0f);
}

void ASailingBoat_v2::UpdateSteeringValue(){
    if(!FMath::IsNearlyZero(KeyboardSteeringInput)){
        SteeringInput = KeyboardSteeringInput;
    }
    else{
        SteeringInput = SteeringWheelInput;
    }
}

void ASailingBoat_v2::SetSteering(float value){
    KeyboardSteeringInput = FMath::Clamp(value, -1.0f, 1.0f);
	UpdateSteeringValue(); 
}

void ASailingBoat_v2::SetSteeringWheelAngle(float NewAngle){
    SteeringWheelAngle = FMath::Clamp(
        NewAngle,
        -MaxSteeringWheelAngle,
        MaxSteeringWheelAngle
    );

	if (SteeringWheelPivot)
	{
		SteeringWheelPivot->SetRelativeRotation(FRotator(SteeringWheelAngle, 0.0f, 0.0f));
	}

    SteeringWheelInput = MaxSteeringWheelAngle > 0.0f ? SteeringWheelAngle / MaxSteeringWheelAngle : 0.0f;

    UpdateSteeringValue();
}

float ASailingBoat_v2::GetSteeringWheelAngle()
{
    return SteeringWheelAngle;
}

void ASailingBoat_v2::SetSheet(EBoatControl Sheet, float Value)
{
	if (Sheet == EBoatControl::MainSheet)
	{
		MainSheet = FMath::Clamp(Value, 0.0f, 1.0f);
	}
}

void ASailingBoat_v2::AddSheet(EBoatControl Sheet, float Delta)
{
	SetSheet(Sheet, GetSheet(Sheet) + Delta);
}

float ASailingBoat_v2::GetSheet(EBoatControl Sheet) const
{
	if (Sheet == EBoatControl::MainSheet)
	{
		return MainSheet;
	}
	return 0.0f;
}

EBoatControl ASailingBoat_v2::GetControlForComponent(const UPrimitiveComponent* Component) const
{
	if (!Component)
	{
		return EBoatControl::None;
	}
	if (Component == SteeringWheelHitbox || Component == SteeringWheelVisual)
	{
		return EBoatControl::SteeringWheel;
	}
	if (Component == MainSheetHandle)
	{
		return EBoatControl::MainSheet;
	}
	return EBoatControl::None;
}

EBoatControl ASailingBoat_v2::TraceControls(const FVector& Start, const FVector& End, FVector& OutHitLocation) const
{
	UPrimitiveComponent* const Candidates[] = { SteeringWheelHitbox, SteeringWheelVisual, MainSheetHandle };

	const FCollisionQueryParams QueryParams(FName(TEXT("SailingControls")), true);

	EBoatControl Result = EBoatControl::None;
	double BestDistanceSquared = TNumericLimits<double>::Max();

	for (UPrimitiveComponent* Candidate : Candidates)
	{
		if (!Candidate)
		{
			continue;
		}

		FHitResult Hit;
		if (Candidate->LineTraceComponent(Hit, Start, End, QueryParams))
		{
			const double DistanceSquared = FVector::DistSquared(Start, Hit.ImpactPoint);
			if (DistanceSquared < BestDistanceSquared)
			{
				BestDistanceSquared = DistanceSquared;
				Result = GetControlForComponent(Candidate);
				OutHitLocation = Hit.ImpactPoint;
			}
		}
	}

	return Result;
}

FVector ASailingBoat_v2::GetControlLocation(EBoatControl Control) const
{
	switch (Control)
	{
	case EBoatControl::SteeringWheel:
		if (SteeringWheelPivot)
		{
			return SteeringWheelPivot->GetComponentLocation();
		}
		if (SteeringWheelHitbox)
		{
			return SteeringWheelHitbox->GetComponentLocation();
		}
		break;
	case EBoatControl::MainSheet:
		if (MainSheetHandle)
		{
			return MainSheetHandle->GetComponentLocation();
		}
		break;
	default:
		break;
	}
	return GetActorLocation();
}

bool ASailingBoat_v2::GetSteeringWheelFrame(FVector& OutCenter, FVector& OutAxis, FVector& OutRefX, FVector& OutRefZ) const
{
	if (!SteeringWheelPivot)
	{
		return false;
	}

	// SetSteeringWheelAngle() turns the pivot around its Y axis, relative to the component it is attached to.
	const USceneComponent* Parent = SteeringWheelPivot->GetAttachParent();
	const FQuat BaseRotation = Parent ? Parent->GetComponentQuat() : FQuat::Identity;

	OutCenter = SteeringWheelPivot->GetComponentLocation();
	OutAxis = BaseRotation.GetAxisY();
	OutRefX = BaseRotation.GetAxisX();
	OutRefZ = BaseRotation.GetAxisZ();
	return true;
}

FString ASailingBoat_v2::GetStatusText() const
{
	return FString::Printf(
		TEXT("boat %.1f kn | heel %.1f deg | pitch %.1f deg | app. wind %.1f m/s at %.0f deg | grot %d%% | boom %.0f deg | wheel %.0f deg"),
		GetSpeedKnots(),
		HeelDeg,
		PitchDeg,
		ApparentWindSpeedMS,
		ApparentWindAngleDeg,
		FMath::RoundToInt(MainSheet * 100.0f),
		BoomAngleDeg,
		SteeringWheelAngle);
}

void ASailingBoat_v2::ApplySpeedLimit()
{
	if (!BoatMesh || !BoatMesh->IsSimulatingPhysics())
	{
		return;
	}

	const FVector Velocity = BoatMesh->GetPhysicsLinearVelocity();
	if (Velocity.Size() > MaxSpeed)
	{
		BoatMesh->SetPhysicsLinearVelocity(Velocity.GetSafeNormal() * MaxSpeed);
	}
}
